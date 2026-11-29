from robot_tokens.cli import main


def test_prices_and_quote(capsys):
    assert main(["prices"]) == 0
    out = capsys.readouterr().out
    assert "electricity" in out
    assert "motion" in out
    assert main(["quote", "motion", "3"]) == 0
    quoted = capsys.readouterr().out
    assert "6 tokens" in quoted


def test_quote_unknown_good_is_an_error(capsys):
    assert main(["quote", "antigravity", "1"]) == 2
    err = capsys.readouterr().err
    assert "unknown good" in err


def test_demo_runs(capsys):
    assert main(["demo", "--balance", "100", "--cap", "80"]) == 0
    out = capsys.readouterr().out
    assert "picked" in out
    assert "remaining budget=" in out
