import pytest

from main import main


# Reusable function to simulate CLI input
@pytest.fixture
def run_cli(monkeypatch, capsys):

    def execute(choices):

        user_inputs = iter(choices)

        monkeypatch.setattr(
            "builtins.input",
            lambda prompt="": next(user_inputs)
        )

        main()

        return capsys.readouterr().out

    return execute


def test_exit(run_cli):

    output = run_cli(["17"])

    assert "Thank you for using the application!" in output


def test_view_products(run_cli):

    output = run_cli(["1", "17"])

    assert "PRODUCT DETAILS" in output
    assert "Rice" in output
    assert "Milk" in output


def test_invalid_choice(run_cli):

    output = run_cli(["99", "17"])

    assert "Invalid choice" in output


def test_invalid_product(run_cli):

    output = run_cli(["4", "P999", "17"])

    assert "Product not found." in output


@pytest.mark.parametrize(
    "condition, expected",
    [
        ("1", "12.00"),
        ("2", "15.00"),
        ("3", "13.80"),
        ("4", "14.40"),
        ("5", "13.20")
    ]
)
def test_cli_demand(run_cli, condition, expected):

    output = run_cli([
        "8",
        "P001",
        condition,
        "17"
    ])

    assert (
        f"Adjusted demand: {expected} units/day"
        in output
    )


def test_cli_replenishment(run_cli):

    output = run_cli([
        "11",
        "P001",
        "2",
        "2",
        "17"
    ])

    assert "Recommended order: 25 units" in output


def test_cli_accuracy(run_cli):

    output = run_cli([
        "16",
        "P001",
        "17"
    ])

    assert "Mean Absolute Error: 2.58 units/day" in output