def category_id(client, name):
    categories = client.get("/categories").json()
    return next(c["id"] for c in categories if c["name"] == name)


def add_expense(client, amount, spent_on, category="Food", note=None):
    return client.post(
        "/expenses",
        json={
            "amount": amount,
            "category_id": category_id(client, category),
            "spent_on": str(spent_on),
            "note": note,
        },
    )