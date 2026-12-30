import pandas as pd


def validate_register(register, contacts):

    issues = []

    for _, row in register.iterrows():

        item_id = row["Item ID"]

        # Missing email
        if pd.isna(row["Email"]) or not str(
            row["Email"]
        ).strip():

            issues.append({
                "Item ID": item_id,
                "Issue": "Missing email address"
            })

        # Missing due date
        if (
            row["Status"] == "Open"
            and pd.isna(row["Date due"])
        ):

            issues.append({
                "Item ID": item_id,
                "Issue": "Missing due date"
            })

        # Invalid date order
        requested = pd.to_datetime(
            row["Date requested"],
            errors="coerce"
        )

        due = pd.to_datetime(
            row["Date due"],
            errors="coerce"
        )

        if (
            pd.notna(requested)
            and pd.notna(due)
            and due < requested
        ):

            issues.append({
                "Item ID": item_id,
                "Issue": "Due date is before request date"
            })

        # Missing escalation contact
        if row["Status"] == "Open":

            match = contacts[
                contacts["Name"] == row["Owed by"]
            ]

            if match.empty:

                issues.append({
                    "Item ID": item_id,
                    "Issue": "Contact not found"
                })

            elif (
                pd.isna(
                    match.iloc[0]["Escalation email"]
                )
            ):

                issues.append({
                    "Item ID": item_id,
                    "Issue": "Missing escalation contact"
                })

    return pd.DataFrame(
        issues,
        columns=["Item ID", "Issue"]
    )