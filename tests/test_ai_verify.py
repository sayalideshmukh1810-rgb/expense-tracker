from app.ai.agent import unsupported_numbers


def test_numbers_copied_from_tools_pass():
    answer = "You spent ₹1,250.00 in November, up 12.5% from October."
    assert unsupported_numbers(answer, ['{"total": "1250.00", "change_percent": 12.5}']) == []


def test_invented_number_is_caught():
    answer = "You spent ₹1,300 in November."
    assert unsupported_numbers(answer, ['{"total": "1250.00"}']) == ["1300"]


def test_numbers_from_the_question_are_allowed():
    assert unsupported_numbers("Here is your 2026 spending.", ["{}", "How much in 2026?"]) == []


def test_small_counts_are_allowed():
    assert unsupported_numbers("Your top 3 categories are below.", ["{}"]) == []