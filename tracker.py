import pandas as pd


def load_data(file):
    sheets = pd.read_excel(file, sheet_name=None)

    return (
        sheets["Register"],
        sheets["Contacts"],
        sheets["Settings"]
    )


def get_today(settings):
    row = settings.loc[
        settings["Setting"] == "Today", "Value"
    ]
    return pd.to_datetime(row.iloc[0])


def find_overdue(register, today):
    df = register.copy()

    df["Date due"] = pd.to_datetime(
        df["Date due"], errors="coerce"
    )

    df["Days overdue"] = (
        today - df["Date due"]
    ).dt.days

    return df[
        (df["Status"] == "Open")
        & (df["Date due"] < today)
    ].copy()


def get_rules(settings):
    values = dict(
        zip(settings["Setting"], settings["Value"])
    )

    return {
        "interval": int(values["Days between reminders"]),
        "escalation_after": int(
            values["Reminders before escalation"]
        )
    }


def assign_reminder_stage(overdue, settings, today):
    df = overdue.copy()
    rules = get_rules(settings)

    df["Last reminder"] = pd.to_datetime(
        df["Last reminder"], errors="coerce"
    )

    def classify(row):
        count = pd.to_numeric(
            row["Reminders sent"], errors="coerce"
        )

        if pd.isna(count):
            return "Check data"

        if count == 0:
            return "Friendly"

        if pd.isna(row["Last reminder"]):
            return "Check data"

        days = (today - row["Last reminder"]).days

        if days < rules["interval"]:
            return "Wait"

        if count >= rules["escalation_after"]:
            return "Escalate"

        return "Firm"

    df["Reminder stage"] = df.apply(
        classify, axis=1
    )

    return df