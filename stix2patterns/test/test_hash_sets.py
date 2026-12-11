import pytest

from stix2patterns.v20.pattern import Pattern as Pattern20
from stix2patterns.v21.pattern import Pattern as Pattern21
from stix2patterns.validator import validate

MD5_A = "a" * 32
MD5_B = "b" * 32
SHA256_A = "a" * 64
SHA256_B = "b" * 64


@pytest.fixture(params=["2.0", "2.1"])
def stix_version(request):
    return request.param


@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
@pytest.mark.parametrize("selector,values", [
    ("MD5", "('{}', '{}')".format(MD5_A, MD5_B)),
    ("MD5", "('{}')".format(MD5_A)),
    ("MD5", "('{}', '{}')".format(MD5_A, MD5_A)),
    ("MD5", "(  '{}' ,\n '{}'  )".format(MD5_A, MD5_B)),
    ("'SHA-256'", "('{}', '{}')".format(SHA256_A, SHA256_B)),
    ("MD5", "()"),
])
def test_valid_hash_sets(stix_version, operator, selector, values):
    pattern = "[file:hashes.{} {} {}]".format(selector, operator, values)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (True, [])


@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
@pytest.mark.parametrize("values", [
    "('short', '{}')".format(MD5_A),
    "('{}', 'short')".format(MD5_A),
    "('{}', '{}')".format(MD5_A, "g" * 32),
    "('{},{}')".format(MD5_A, MD5_B),
    "('{}\\',{}')".format(MD5_A, MD5_B),
    "({})".format("1" * 32),
])
def test_invalid_hash_set_members(stix_version, operator, values):
    pattern = "[file:hashes.MD5 {} {}]".format(operator, values)
    passed, errors = validate(pattern, stix_version=stix_version, ret_errs=True)
    assert passed is False
    assert errors
    assert all("is not a valid MD5 hash" in error for error in errors)


@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
def test_hash_set_reports_each_invalid_member(stix_version, operator):
    pattern = "[file:hashes.MD5 {} ('short', '{}', 'invalid')]".format(operator, MD5_A)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (
        False,
        ["FAIL: 'short' is not a valid MD5 hash", "FAIL: 'invalid' is not a valid MD5 hash"],
    )


@pytest.mark.parametrize("pattern,expected", [
    ("[file:hashes.MD5 = '{}']".format(MD5_A), True),
    ("[file:hashes.MD5 = 'short']", False),
    ("[file:hashes[*] IN ('opaque,one', 'opaque-two')]", True),
    ("[file:hashes.'x-custom' NOT IN ('opaque,one', 'opaque-two')]", True),
    ("[file:name IN ('one,two', 'three')]", True),
    ("[file:size NOT IN (1024, 2048)]", True),
])
def test_hash_set_validation_preserves_other_comparisons(stix_version, pattern, expected):
    assert validate(pattern, stix_version=stix_version) is expected


@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
def test_hash_set_inspection_shape_is_unchanged(stix_version, operator):
    values = "('{}','{}')".format(MD5_A, MD5_B)
    pattern_class = Pattern20 if stix_version == "2.0" else Pattern21
    inspected = pattern_class("[file:hashes.MD5 {} {}]".format(operator, values)).inspect()
    assert inspected.comparisons == {"file": [(["hashes", "MD5"], operator, values)]}


@pytest.mark.parametrize("length", [32, 40, 56, 64, 96, 128])
@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
def test_md6_hash_set_lengths(stix_version, operator, length):
    pattern = "[file:hashes.MD6 {} ('{}')]".format(operator, "a" * length)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (True, [])


@pytest.mark.parametrize("length", [32, 40, 56, 64, 96, 128])
def test_md6_scalar_lengths(stix_version, length):
    pattern = "[file:hashes.MD6 = '{}']".format("a" * length)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (True, [])


@pytest.mark.parametrize("operator", ["IN", "NOT IN"])
@pytest.mark.parametrize("value", ["a" * 32 + "z", "a" * 32 + "," + "b" * 32])
def test_md6_hash_set_rejects_prefix_matches(stix_version, operator, value):
    pattern = "[file:hashes.MD6 {} ('{}')]".format(operator, value)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (
        False, ["FAIL: '{}' is not a valid MD6 hash".format(value)],
    )


def test_md6_scalar_rejects_invalid_suffix(stix_version):
    value = "a" * 32 + "z"
    pattern = "[file:hashes.MD6 = '{}']".format(value)
    assert validate(pattern, stix_version=stix_version, ret_errs=True) == (
        False, ["FAIL: '{}' is not a valid MD6 hash".format(value)],
    )
