STAGE_PRIORITY = {
    "Friendly": 1,
    "Firm": 2,
    "Escalate": 3
}


def generate_email(person, items):
    highest_stage = max(
        items["Reminder stage"],
        key=lambda x: STAGE_PRIORITY[x]
    )

    lines = []

    for _, row in items.iterrows():
        due = row["Date due"].strftime("%B %d, %Y")

        lines.append(
            f"- {row['Project']}: {row['Item']} "
            f"(Due: {due})"
        )

    item_list = "\n".join(lines)

    if highest_stage == "Friendly":

        subject = "Friendly Reminder: Outstanding Items"

        body = f"""Hi {person},

I hope you're doing well.

I'm following up on these outstanding items:

{item_list}

Could you please provide an update?

Thank you.
"""

    elif highest_stage == "Firm":

        subject = "Follow-Up Required: Overdue Items"

        body = f"""Hi {person},

The following items remain overdue:

{item_list}

Please confirm when we can expect delivery.

Thank you.
"""

    else:

        subject = "Escalation: Outstanding Project Items"

        blocking = [
            str(value)
            for value in items["Blocking"].dropna().unique()
            if str(value).strip()
        ]

        impact = (
            "These items are holding up: "
            + "; ".join(blocking)
            + "."
            if blocking else ""
        )

        body = f"""Hi {person},

We are escalating the following outstanding items:

{item_list}

{impact}

Please provide an update on the expected delivery dates.

Thank you.
"""

    return subject, body, highest_stage