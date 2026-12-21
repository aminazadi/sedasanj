from sqlalchemy.dialects import postgresql

from app.routers.admin_users import UserFilters, users_query
from app.services.assistant_tools import SearchCallsArguments
from app.services.phone_numbers import latin_digits, normalize_call_number


def test_normalizes_persian_and_arabic_digits() -> None:
    assert normalize_call_number("۰۹۱۲۱۲۳۴۵۶۷") == "09121234567"
    assert normalize_call_number("٠٩١٢١٢٣٤٥٦٧") == "09121234567"


def test_latin_digits_converts_both_digit_sets_and_keeps_symbols() -> None:
    assert latin_digits("+۹۸ ۹۱۲-١٢٣ ۴۵۶۷") == "+98 912-123 4567"


def test_normalizes_iranian_country_code_variants() -> None:
    assert normalize_call_number("+98 912 123 4567") == "09121234567"
    assert normalize_call_number("0098-912-123-4567") == "09121234567"
    assert normalize_call_number("98 (0) 912 123 4567") == "09121234567"


def test_normalizes_local_number_without_trunk_prefix() -> None:
    assert normalize_call_number("9121234567") == "09121234567"


def test_preserves_asterisk_extensions_as_ascii_digits() -> None:
    assert normalize_call_number(" داخلی ۱۲۳ ") == "123"


def test_assistant_search_arguments_normalize_phone_and_extension() -> None:
    args = SearchCallsArguments(phone="۰۹۱۲۱۲۳۴۵۶۷", extension="٠١٠٢")
    assert args.phone == "09121234567"
    assert args.extension == "0102"


def test_admin_user_search_matches_numbers_typed_in_persian_digits() -> None:
    compiled = users_query(UserFilters(q="۰۹۱۲۱۲۳۴۵۶۷")).compile(dialect=postgresql.dialect())
    assert "%09121234567%" in compiled.params.values()


def test_admin_user_search_preserves_digits_in_names() -> None:
    compiled = users_query(UserFilters(q="شرکت ۱۲")).compile(dialect=postgresql.dialect())
    assert "%شرکت ۱۲%" in compiled.params.values()
