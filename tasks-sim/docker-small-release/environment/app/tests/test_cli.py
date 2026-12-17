from ledger import cli


def test_unknown():
    assert cli.main(["nope"]) == 2
