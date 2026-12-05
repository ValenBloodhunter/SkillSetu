"""
SkillSetu - Live myScheme Government Scheme Integration

Automates the official myScheme eligibility questionnaire via Playwright
using the user's profile and parses structured scheme details (overview,
eligibility, benefits, application process) from official myScheme pages.

Important:
- Schemes are never hardcoded.
- Only official myscheme.gov.in URLs are accepted.
- Playwright and BeautifulSoup are lazily imported so the module stays
  importable and unit-testable in lightweight environments.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

MYSCHEME_SEARCH_URL = "https://search.myscheme.gov.in/"
MYSCHEME_BASE_URL = "https://www.myscheme.gov.in/"
SOURCE_NAME = "myScheme"

OFFICIAL_HOSTS = {
    "myscheme.gov.in",
    "www.myscheme.gov.in",
    "search.myscheme.gov.in",
}

QUESTION_FIELDS = {
    "gender",
    "age",
    "maritalStatus",
    "state",
    "residence",
    "caste",
    "disability",
    "minority",
    "isStudent",
    "employmentStatus",
    "isBpl",
    "isEconomicDistress",
    "annualFamilyIncome",
    "annualParentIncome",
}

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
]


def _clean(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def _normal(value: Any) -> str:
    return _clean(value).lower()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _profile_value(profile: Dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key not in profile:
            continue
        value = profile[key]
        if value is not None and value != "":
            return value
    return None


def _normalise_profile(profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    data = dict(profile or {})

    aliases = {
        "sex": "gender",
        "marital": "marital_status",
        "maritalStatus": "marital_status",
        "residence_type": "residence",
        "area": "residence",
        "employmentStatus": "employment_status",
        "isEconomicDistress": "is_economic_distress",
        "annualFamilyIncome": "annual_family_income",
        "family_income": "annual_family_income",
        "annualParentIncome": "annual_parent_income",
        "parent_income": "annual_parent_income",
    }
    for old, new in aliases.items():
        if new not in data and old in data:
            data[new] = data[old]

    defaults = {
        "gender": "Male",
        "age": 18,
        "state": "Andhra Pradesh",
        "residence": "Rural",
        "caste": "General",
        "disability": "No",
        "minority": "No",
        "is_student": False,
        "employment_status": "Unemployed",
        "marital_status": "Never Married",
        "is_bpl": False,
        "is_economic_distress": False,
        "annual_family_income": 0,
        "annual_parent_income": 0,
    }
    for key, val in defaults.items():
        data.setdefault(key, val)

    # Guard against unsupported placeholder UI choices
    if _normal(data.get("caste")) == "other":
        data["caste"] = "General"
    if _normal(data.get("state")) == "other":
        data["state"] = "Andhra Pradesh"

    return data


def _answer_for(profile: Dict[str, Any], field_name: str) -> Any:
    mapping = {
        "gender": ("gender",),
        "age": ("age",),
        "maritalStatus": ("marital_status", "maritalStatus"),
        "state": ("state",),
        "residence": ("residence", "residence_type"),
        "caste": ("caste", "category"),
        "disability": ("disability",),
        "minority": ("minority",),
        "isStudent": ("is_student", "isStudent"),
        "employmentStatus": ("employment_status", "employmentStatus"),
        "isBpl": ("is_bpl", "isBpl"),
        "isEconomicDistress": ("is_economic_distress", "isEconomicDistress"),
        "annualFamilyIncome": ("annual_family_income", "annualFamilyIncome"),
        "annualParentIncome": ("annual_parent_income", "annualParentIncome"),
    }
    return _profile_value(profile, *mapping.get(field_name, ()))


def _candidate_answers(answer: Any) -> List[str]:
    if isinstance(answer, bool):
        return ["Yes", "yes", "true"] if answer else ["No", "no", "false"]

    raw = _clean(answer)
    values = [raw]

    aliases = {
        "general": ["General"],
        "obc": ["OBC", "Other Backward Class (OBC)"],
        "sc": ["SC", "Scheduled Caste (SC)"],
        "st": ["ST", "Scheduled Tribe (ST)"],
        "pvtg": ["PVTG", "Particularly Vulnerable Tribal Group (PVTG)"],
        "dnt": ["DNT", "De-Notified, Nomadic, and Semi-Nomadic (DNT) communities"],
        "self employed": [
            "Self-Employed/ Entrepreneur",
            "Self-Employed/Entrepreneur",
            "Self Employed",
        ],
        "self-employed": [
            "Self-Employed/ Entrepreneur",
            "Self-Employed/Entrepreneur",
            "Self Employed",
        ],
        "self-employed/ entrepreneur": [
            "Self-Employed/ Entrepreneur",
            "Self-Employed/Entrepreneur",
        ],
        "daily wage worker": [
            "Employed",
            "Self-Employed/ Entrepreneur",
            "Unemployed",
        ],
        "other": ["Transgender", "Unemployed", "General"],
    }
    values.extend(aliases.get(raw.lower(), []))
    return values


def _official_scheme_url(url: str) -> str:
    """Validate and normalize official myScheme scheme URLs."""
    if not url:
        return ""

    absolute = urljoin(MYSCHEME_BASE_URL, url)
    parsed = urlparse(absolute)
    host = (parsed.netloc or "").lower()

    if parsed.scheme != "https" or host not in OFFICIAL_HOSTS:
        return ""
    if "/schemes/" not in parsed.path.lower():
        return ""

    result = f"https://{host}{parsed.path}"
    if parsed.query:
        result += f"?{parsed.query}"
    return result


def _extract_section_text(text: str, heading_pattern: str, stop_patterns: List[str]) -> str:
    """Extract a named section snippet from plain scheme page text."""
    stop_union = "|".join(stop_patterns)
    regex = rf"(?:^|\b)(?:{heading_pattern})\s*[:\-]?\s*(.+?)(?=\b(?:{stop_union})\b|$)"
    match = re.search(regex, text, flags=re.IGNORECASE)
    if not match:
        return ""
    snippet = _clean(match.group(1))
    return snippet[:1200]


def _detect_scheme_state(text: str, title: str) -> str:
    """
    Detect if the scheme page explicitly names an Indian state or indicates
    a Central / All-India scheme rather than blindly stamping profile state.
    """
    combined = f"{title} {text[:1500]}".lower()
    if any(term in combined for term in ("central sector", "centrally sponsored", "ministry of", "government of india", "all india")):
        # Check if a specific state is explicitly in the title first
        for state in INDIAN_STATES:
            if state.lower() in title.lower():
                return state
        return "All India"

    for state in INDIAN_STATES:
        if re.search(rf"\b{re.escape(state.lower())}\b", combined):
            return state

    return ""


def _parse_scheme_html(html: str, url: str, fallback_state: str = "") -> Optional[Dict[str, Any]]:
    """
    Parse raw myScheme HTML into a structured scheme dictionary.
    Cleanly strips nav/header/footer noise and extracts Overview,
    Eligibility, Benefits, and Application Process where present.
    """
    if not html:
        return None

    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "svg", "noscript", "header", "footer", "nav"]):
            tag.decompose()

        title = ""
        heading = soup.find("h1")
        if heading:
            title = _clean(heading.get_text(" "))
        if not title and soup.title:
            title = _clean(soup.title.get_text(" "))
        if not title:
            title = "Government Scheme"

        main_root = soup.find("main") or soup.find("article") or soup.body or soup
        full_text = _clean(main_root.get_text(" "))
    except Exception:
        title_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.IGNORECASE | re.DOTALL)
        title = _clean(re.sub(r"<[^>]+>", " ", title_match.group(1))) if title_match else "Government Scheme"
        no_scripts = re.sub(r"<(script|style|svg|noscript|nav|header|footer)[^>]*>.*?</\1>", " ", html, flags=re.IGNORECASE | re.DOTALL)
        full_text = _clean(re.sub(r"<[^>]+>", " ", no_scripts))

    if not full_text:
        return None

    section_stops = [
        "Details", "Benefits", "Eligibility", "Exclusions",
        "Application Process", "Documents Required", "Frequently Asked Questions",
        "Sources And References",
    ]

    details = _extract_section_text(full_text, "Details|Overview|About", section_stops)
    benefits = _extract_section_text(full_text, "Benefits", section_stops)
    eligibility = _extract_section_text(full_text, "Eligibility", section_stops)
    application = _extract_section_text(full_text, "Application Process|How to Apply", section_stops)

    description = details or full_text[:1500]
    detected_state = _detect_scheme_state(full_text, title) or fallback_state

    return {
        "scheme_name": title,
        "description": description,
        "eligibility_signals": eligibility,
        "benefits": benefits,
        "application_info": application,
        "url": url,
        "source": SOURCE_NAME,
        "state": detected_state,
        "category": "",
        "fetched_at": _now(),
    }


# ---------------------------------------------------------------------------
# Playwright Questionnaire Automation
# ---------------------------------------------------------------------------

def _visible_radio_names(page: Any) -> List[str]:
    names: List[str] = []
    radios = page.locator('input[type="radio"]:visible')
    for index in range(radios.count()):
        try:
            name = radios.nth(index).get_attribute("name")
            if name and name not in names:
                names.append(name)
        except Exception:
            continue
    return names


def _choose_radio(page: Any, name: str, answer: Any) -> bool:
    candidates = {_normal(value) for value in _candidate_answers(answer)}
    radios = page.locator(f'input[type="radio"][name="{name}"]')
    selected = None

    for index in range(radios.count()):
        radio = radios.nth(index)
        value = _normal(radio.get_attribute("value"))
        if value in candidates:
            selected = radio
            break

        radio_id = radio.get_attribute("id")
        if radio_id:
            label = page.locator(f'label[for="{radio_id}"]')
            if label.count():
                try:
                    if _normal(label.first.inner_text()) in candidates:
                        selected = radio
                        break
                except Exception:
                    pass

    if selected is None:
        logger.debug("No radio match for %s=%r", name, answer)
        return False

    radio_id = selected.get_attribute("id")
    if radio_id:
        label = page.locator(f'label[for="{radio_id}"]')
        if label.count():
            try:
                label.first.click(force=True, timeout=5000)
                page.wait_for_timeout(300)
                if selected.is_checked():
                    return True
            except Exception:
                pass

    try:
        selected.click(force=True, timeout=5000)
        page.wait_for_timeout(300)
        if selected.is_checked():
            return True
    except Exception:
        pass

    try:
        selected.evaluate(
            """element => {
                element.click();
                element.dispatchEvent(new Event('input', {bubbles: true}));
                element.dispatchEvent(new Event('change', {bubbles: true}));
            }"""
        )
        page.wait_for_timeout(300)
        return selected.is_checked()
    except Exception:
        return False


def _option_texts(select: Any) -> List[str]:
    values: List[str] = []
    options = select.locator("option")
    for index in range(options.count()):
        try:
            text = _clean(options.nth(index).inner_text())
            if text:
                values.append(text)
        except Exception:
            continue
    return values


def _looks_like_age_select(select: Any) -> bool:
    return sum(1 for value in _option_texts(select) if value.isdigit()) >= 30


def _select_from_element(select: Any, answer: Any) -> bool:
    desired = _clean(answer)
    try:
        select.select_option(label=desired)
        if _clean(select.input_value()):
            return True
    except Exception:
        pass

    try:
        select.select_option(value=desired)
        return True
    except Exception:
        pass

    options = select.locator("option")
    for index in range(options.count()):
        option = options.nth(index)
        try:
            if _normal(option.inner_text()) != _normal(desired):
                continue
            value = option.get_attribute("value")
            if value is not None:
                select.select_option(value=value)
                return True
        except Exception:
            continue
    return False


def _answer_named_select(page: Any, field_name: str, answer: Any) -> bool:
    selects = page.locator(f'select[name="{field_name}"]:visible')
    if not selects.count():
        return False
    return _select_from_element(selects.first, answer)


def _answer_age(page: Any, answer: Any) -> bool:
    named = page.locator('select[name="age"]:visible')
    if named.count():
        return _select_from_element(named.first, answer)

    selects = page.locator("select:visible")
    for index in range(selects.count()):
        select = selects.nth(index)
        if _looks_like_age_select(select):
            return _select_from_element(select, answer)
    return False


def _answer_state(page: Any, answer: Any) -> bool:
    named = page.locator('select[name="state"]:visible')
    if named.count():
        return _select_from_element(named.first, answer)

    wanted = _normal(answer)
    selects = page.locator("select:visible")
    for index in range(selects.count()):
        select = selects.nth(index)
        options = {_normal(v) for v in _option_texts(select)}
        if wanted in options:
            return _select_from_element(select, answer)
    return False


def _answer_marital(page: Any, answer: Any) -> bool:
    if _answer_named_select(page, "maritalStatus", answer):
        return True

    marital_options = {"never married", "married", "divorced", "separated", "widowed", "unmarried"}
    selects = page.locator("select:visible")
    for index in range(selects.count()):
        select = selects.nth(index)
        options = {_normal(v) for v in _option_texts(select)}
        if options & marital_options:
            return _select_from_element(select, answer)
    return False


def _answer_input(page: Any, field_name: str, answer: Any) -> bool:
    inputs = page.locator(f'input[name="{field_name}"]:not([type="radio"]):visible')
    if not inputs.count():
        return False
    try:
        inputs.first.fill(str(answer))
        page.wait_for_timeout(200)
        return True
    except Exception:
        return False


def _answer_field(page: Any, profile: Dict[str, Any], field_name: str) -> bool:
    answer = _answer_for(profile, field_name)
    if answer is None:
        raise RuntimeError(f"No profile answer available for myScheme field: {field_name}")

    radio = page.locator(f'input[type="radio"][name="{field_name}"]:visible')
    if radio.count():
        return _choose_radio(page, field_name, answer)

    if field_name == "age":
        return _answer_age(page, answer)
    if field_name == "state":
        return _answer_state(page, answer)
    if field_name == "maritalStatus":
        return _answer_marital(page, answer)
    if _answer_named_select(page, field_name, answer):
        return True
    return _answer_input(page, field_name, answer)


def _detect_select_fields(page: Any, answered: set[str], profile: Dict[str, Any]) -> List[str]:
    fields: List[str] = []
    selects = page.locator("select:visible")

    for index in range(selects.count()):
        name = selects.nth(index).get_attribute("name")
        if name and name in QUESTION_FIELDS and name not in answered:
            fields.append(name)

    if "age" not in answered and "age" not in fields:
        for index in range(selects.count()):
            if _looks_like_age_select(selects.nth(index)):
                fields.append("age")
                break

    if "state" not in answered and "state" not in fields:
        state = _answer_for(profile, "state")
        if state:
            wanted = _normal(state)
            for index in range(selects.count()):
                if wanted in {_normal(v) for v in _option_texts(selects.nth(index))}:
                    fields.append("state")
                    break

    if "maritalStatus" not in answered and "maritalStatus" not in fields:
        marital_options = {"never married", "married", "divorced", "separated", "widowed", "unmarried"}
        for index in range(selects.count()):
            if {_normal(v) for v in _option_texts(selects.nth(index))} & marital_options:
                fields.append("maritalStatus")
                break

    return fields


def _detect_input_fields(page: Any, answered: set[str]) -> List[str]:
    fields: List[str] = []
    inputs = page.locator('input[type="number"]:visible, input[type="text"]:visible')
    for index in range(inputs.count()):
        name = inputs.nth(index).get_attribute("name")
        if name and name in QUESTION_FIELDS and name not in answered:
            fields.append(name)
    return fields


def _visible_supported_fields(page: Any, answered: set[str], profile: Dict[str, Any]) -> List[str]:
    fields: List[str] = []
    for name in _visible_radio_names(page):
        if name in QUESTION_FIELDS and name not in answered:
            fields.append(name)
    for name in _detect_select_fields(page, answered, profile):
        if name not in fields:
            fields.append(name)
    for name in _detect_input_fields(page, answered):
        if name not in fields:
            fields.append(name)
    return fields


def _unknown_required_radios(page: Any, answered: set[str]) -> List[str]:
    return [
        name
        for name in _visible_radio_names(page)
        if name not in QUESTION_FIELDS and name not in answered
    ]


def _click_continue(page: Any) -> bool:
    selectors = [
        'button:has-text("Next"):visible',
        'button:has-text("Submit"):visible',
        'button[type="submit"]:visible',
        'input[type="submit"]:visible',
    ]
    for selector in selectors:
        buttons = page.locator(selector)
        for index in range(buttons.count()):
            try:
                buttons.nth(index).click(force=True, timeout=5000)
                page.wait_for_timeout(900)
                return True
            except Exception:
                continue
    return False


def _click_skip_to_results(page: Any) -> bool:
    skip = page.get_by_text("Skip to Results", exact=True)
    if not skip.count():
        return False
    try:
        skip.first.click(force=True, timeout=5000)
        page.wait_for_timeout(1200)
        return True
    except Exception:
        return False


def _extract_scheme_links(page: Any) -> List[str]:
    links = page.locator('a[href*="/schemes/"]')
    results: List[str] = []
    seen = set()

    for index in range(links.count()):
        try:
            href = links.nth(index).get_attribute("href")
            url = _official_scheme_url(href or "")
            if not url or url in seen:
                continue
            seen.add(url)
            results.append(url)
        except Exception:
            continue
    return results


def _parse_scheme_page(page: Any, url: str, fallback_state: str = "") -> Optional[Dict[str, Any]]:
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(800)
        return _parse_scheme_html(page.content(), url=url, fallback_state=fallback_state)
    except Exception as exc:
        logger.warning("Failed to parse myScheme page %s: %s", url, exc)
        return None


def _is_results_page(page: Any) -> bool:
    url = page.url.lower()
    return "/search/user-journey" in url or "/search?" in url


def _run_questionnaire(page: Any, profile: Dict[str, Any]) -> List[str]:
    page.goto(MYSCHEME_SEARCH_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1200)

    start = page.get_by_text("Find Schemes For You", exact=True)
    if not start.count():
        start = page.get_by_text("Find Schemes For You")
    if not start.count():
        raise RuntimeError("Could not start myScheme questionnaire.")

    start.first.click(force=True)
    page.wait_for_timeout(1000)

    answered: set[str] = set()
    for _ in range(1, 30):
        if _is_results_page(page):
            page.wait_for_timeout(1500)
            return _extract_scheme_links(page)

        answered_on_page = False
        for _ in range(1, 15):
            fields = _visible_supported_fields(page, answered, profile)
            if not fields:
                break

            progress = False
            for field_name in fields:
                if field_name in answered:
                    continue
                if not _answer_field(page, profile, field_name):
                    raise RuntimeError(f"Could not answer myScheme field {field_name!r}.")
                answered.add(field_name)
                progress = True
                answered_on_page = True
                page.wait_for_timeout(350)

            if not progress:
                break

        unknown = _unknown_required_radios(page, answered)
        if unknown:
            raise RuntimeError("myScheme introduced an unsupported questionnaire field: " + ", ".join(unknown))

        if _is_results_page(page):
            return _extract_scheme_links(page)
        if _click_continue(page):
            continue
        if _click_skip_to_results(page):
            continue

        raise RuntimeError(
            "Could not continue the myScheme questionnaire."
            if answered_on_page
            else "No questionnaire field or continue control could be processed."
        )

    raise RuntimeError("myScheme questionnaire exceeded the maximum number of pages.")


def fetch_schemes(profile: Dict[str, Any], max_schemes: int = 12) -> List[Dict[str, Any]]:
    """Fetch live government schemes from the official myScheme portal."""
    normalized = _normalise_profile(profile)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.warning("Playwright is not installed; live myScheme scraping is unavailable.")
        return []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                urls = _run_questionnaire(page, normalized)
                if not urls:
                    return []

                schemes: List[Dict[str, Any]] = []
                for url in urls[:max_schemes]:
                    scheme = _parse_scheme_page(page, url, fallback_state="")
                    if scheme:
                        schemes.append(scheme)
                return schemes
            finally:
                browser.close()
    except Exception as exc:
        logger.warning("myScheme retrieval failed: %s", exc)
        return []
