import pytest
import vault


@pytest.mark.parametrize(
    "text",
    [
        "log in as jane with password hunter2, then look",
        "password: hunter2",
        "the password is hunter2.",
        "password 'hunter2' works",
        "with password hunter2Secret! and look",
    ],
)
def test_a_password_in_the_request_is_hidden(text: str) -> None:
    vault.learn_text(text)

    assert "hunter2" not in vault.hide(text)
    assert vault.reveal(vault.hide(text)) == text


@pytest.mark.parametrize(
    "text", ["check the password field is shown", "password is required", "password is invalid!"]
)
def test_ordinary_words_are_not_taken_for_passwords(text: str) -> None:
    vault.learn_text(text)

    assert vault.hide(text) == text


def test_secrets_in_an_address_are_hidden_and_can_be_put_back() -> None:
    address = "https://jane:pw12@shop.test/?token=abc%2F1&keyword=shoes"
    vault.learn_address(address)

    hidden = vault.hide(address)
    assert "pw12" not in hidden
    assert "abc" not in hidden
    assert "shoes" in hidden
    assert vault.reveal(hidden) == address


def test_hiding_twice_changes_nothing_more() -> None:
    vault.learn("password")

    assert vault.hide(vault.hide("my password")) == "my [password]"


def test_a_saved_test_reads_the_password_from_the_environment() -> None:
    vault.learn("hunter2")
    code = vault.hide_code(
        "def test(page):\n    page.fill('hunter2')\n    page.goto('https://x/?t=hunter2&a=1')\n"
    )

    assert "hunter2" not in code
    assert "page.fill(os.environ['MOTHLAMP_PASSWORD'])" in code
    assert "'https://x/?t=' + os.environ['MOTHLAMP_PASSWORD'] + '&a=1'" in code


def test_a_missing_password_is_taken_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert vault.missing("[password] and [password 2]") == [1, 2]
    monkeypatch.setenv("MOTHLAMP_PASSWORD_2", "second")

    assert vault.missing("[password] and [password 2]") == [1]
    assert vault.reveal("[password 2]") == "second"
