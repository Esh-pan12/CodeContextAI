
from backend.processing.parser import parse_code, parse_file


sample_code = """
def calculate_total(price, quantity):
    return price * quantity

class ShoppingCart:
    def add_item(self, item):
        print(item)
"""


def test_parse_code_extracts_elements():
    result = parse_code(sample_code, "python")

    names = [element["name"] for element in result["elements"]]

    assert "calculate_total" in names
    assert "ShoppingCart" in names
    assert "add_item" in names


def test_parse_file_extracts_file_metadata():
    file_result = parse_file({
        "path": "src/main.py",
        "content": sample_code,
    })

    assert file_result["file_path"] == "src/main.py"
    assert file_result["language"] == "python"
