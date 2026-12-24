from dataflow.etl.duplicates import classify


def test_only_business_fields(sales):
    first = sales[0]
    accepted = {"S001": first}
    assert classify(dict(first, record=2, line=3, amount=45000), accepted) == "duplicate"
    assert classify(dict(first, quantity=4), accepted) == "conflict"
    assert classify(dict(first, sale_id="s001"), accepted) == "valid"
    assert accepted["S001"]["quantity"] == 3
