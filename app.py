import streamlit as st
import pandas as pd
from io import BytesIO
import hashlib

from tracker import (
    load_data,
    get_today,
    find_overdue,
    assign_reminder_stage
)

from email_generator import generate_email
from validation import validate_register


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Outstanding Items Chaser",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Outstanding Items Chaser")
st.caption("Project Management Follow-Up Dashboard")


# ==========================================
# UPLOAD EXCEL
# ==========================================

uploaded_file = st.file_uploader(
    "Upload your Excel file",
    type=["xlsx"]
)


if uploaded_file is not None:

    # Detect changes to the uploaded file
    file_bytes = uploaded_file.getvalue()
    file_id = hashlib.sha256(file_bytes).hexdigest()

    if st.session_state.get("file_id") != file_id:

        register, contacts, settings = load_data(
            BytesIO(file_bytes)
        )

        st.session_state.file_id = file_id
        st.session_state.register = register.copy()
        st.session_state.contacts = contacts.copy()
        st.session_state.settings = settings.copy()
        st.session_state.approved_drafts = {}

    register = st.session_state.register
    contacts = st.session_state.contacts
    settings = st.session_state.settings

    today = get_today(settings)
    overdue = find_overdue(register, today)

    st.success("Excel file loaded successfully!")

    # ==========================================
    # DASHBOARD METRICS
    # ==========================================

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Items", len(register))
    col2.metric("Overdue Items", len(overdue))
    col3.metric(
        "People with Overdue Items",
        overdue["Owed by"].nunique()
    )

    st.divider()

    # ==========================================
    # OVERDUE ITEMS BY PROJECT
    # ==========================================

    st.subheader("📊 Overdue Items by Project")

    project_summary = (
        overdue.groupby("Project")
        .size()
        .reset_index(name="Overdue Items")
    )

    st.dataframe(
        project_summary,
        use_container_width=True
    )

    # ==========================================
    # OVERDUE ITEMS BY PERSON
    # ==========================================

    st.subheader("👥 Overdue Items by Person")

    person_summary = (
        overdue.groupby("Owed by")
        .size()
        .reset_index(name="Overdue Items")
    )

    st.dataframe(
        person_summary,
        use_container_width=True
    )

    # ==========================================
    # DETAILED OVERDUE ITEMS
    # ==========================================

    st.subheader("📋 Detailed Overdue Items")

    st.dataframe(
        overdue[
            [
                "Item ID",
                "Project",
                "Item",
                "Owed by",
                "Date due",
                "Days overdue",
                "Priority"
            ]
        ],
        use_container_width=True
    )

    st.divider()

    # ==========================================
    # REMINDER STAGES
    # ==========================================

    st.header("📧 Automated Follow-Up Emails")

    staged = assign_reminder_stage(
        overdue,
        settings,
        today
    )

    st.subheader("Reminder Status")

    st.dataframe(
        staged[
            [
                "Item ID",
                "Owed by",
                "Project",
                "Reminder stage"
            ]
        ],
        use_container_width=True
    )

    actionable = staged[
        staged["Reminder stage"].isin(
            ["Friendly", "Firm", "Escalate"]
        )
    ]

    # ==========================================
    # EMAIL DRAFTS WITH APPROVAL SAFEGUARDS
    # ==========================================

    st.subheader("Generated Email Drafts")

    if actionable.empty:
        st.info("No follow-up emails are needed today.")

    else:

        for person, group in actionable.groupby("Owed by"):
            requesters = group["Requested by"].dropna().unique().tolist()
            requester = ", ".join(requesters)
        

            subject, body, stage = generate_email(
                person,
                group
            )

            # Unique key for recipient/requester pair
            draft_key = person

            with st.expander(
                f"{person} | {stage} | Requested by: {requester}"
            ):

                st.write("**Recipient:**", person)
                st.write("**Review required from:**", requester)
                st.write("**Reminder stage:**", stage)

                # Find recipient contact
                contact_match = contacts[
                    contacts["Name"] == person
                ]

                recipient_email = None
                escalation_email = None
                escalation_name = None

                if not contact_match.empty:

                    contact = contact_match.iloc[0]

                    recipient_email = contact["Email"]
                    escalation_email = contact["Escalation email"]
                    escalation_name = contact["Escalation contact"]

                # Validate recipient email
                valid_recipient = (
                    isinstance(recipient_email, str)
                    and "@" in recipient_email
                    and recipient_email.strip() != ""
                )

                if valid_recipient:
                    st.write("**To:**", recipient_email)
                else:
                    st.error(
                        "Recipient email is missing or invalid. "
                        "Approval is disabled."
                    )

                # Validate escalation CC
                valid_escalation = True

                if stage == "Escalate":

                    valid_escalation = (
                        isinstance(escalation_email, str)
                        and "@" in escalation_email
                        and escalation_email.strip() != ""
                    )

                    if valid_escalation:

                        st.write("**CC:**", escalation_email)

                        st.caption(
                            f"Escalation contact: {escalation_name}"
                        )

                    else:

                        st.error(
                            "Escalation contact is missing or invalid. "
                            "Approval is disabled."
                        )

                can_approve = (
                    valid_recipient
                    and valid_escalation
                )

                # Editable email fields
                edited_subject = st.text_input(
                    "Subject",
                    value=subject,
                    key=f"subject_{draft_key}"
                )

                edited_body = st.text_area(
                    "Email Body",
                    value=body,
                    height=300,
                    key=f"body_{draft_key}"
                )

                # Approve draft
                if st.button(
                    "✅ Approve Draft",
                    key=f"approve_{draft_key}",
                    disabled=not can_approve
                ):

                    st.session_state.approved_drafts[draft_key] = {
                        "recipient": person,
                        "recipient_email": recipient_email,
                        "requester": requester,
                        "cc": (
                            escalation_email
                            if stage == "Escalate"
                            else None
                        ),
                        "subject": edited_subject,
                        "body": edited_body,
                        "stage": stage,
                        "item_ids": group["Item ID"].tolist()
                    }

                    st.success(
                        "Draft approved successfully! "
                        "No email was sent."
                    )

                if draft_key in st.session_state.approved_drafts:
                    st.success("✅ Approved")

                st.info(
                    "All emails are drafts. "
                    "Nothing is sent automatically."
                )

    st.divider()

    # ==========================================
    # MARK ITEMS AS RECEIVED
    # ==========================================

    st.header("✅ Update Outstanding Items")

    open_items = register[
        register["Status"] == "Open"
    ]

    if not open_items.empty:

        item_options = {
            row["Item ID"]: (
                f"{row['Item ID']} | "
                f"{row['Project']} | "
                f"{row['Item']}"
            )
            for _, row in open_items.iterrows()
        }

        selected_id = st.selectbox(
            "Select an outstanding item",
            options=list(item_options.keys()),
            format_func=lambda item_id: item_options[item_id]
        )

        if st.button("✅ Mark as Received"):

            mask = (
                st.session_state.register["Item ID"]
                == selected_id
            )

            st.session_state.register.loc[
                mask, "Status"
            ] = "Received"

            st.session_state.register.loc[
                mask, "Date received"
            ] = today

            # Remove approved drafts containing this item
            stale_keys = [
                key
                for key, email in
                st.session_state.approved_drafts.items()
                if selected_id in email["item_ids"]
            ]

            for key in stale_keys:
                del st.session_state.approved_drafts[key]

            st.rerun()

    else:
        st.info("All items are closed.")

    st.divider()

    # ==========================================
    # APPROVED EMAIL SUMMARY
    # ==========================================

    st.header("📨 Approved Email Drafts")

    approved = st.session_state.approved_drafts

    if approved:

        for draft_key, email in approved.items():

            with st.expander(
                f"✅ {email['recipient']} | {email['requester']}"
            ):

                st.write("**Recipient:**", email["recipient"])
                st.write("**To:**", email["recipient_email"])
                st.write("**Requested by:**", email["requester"])
                st.write("**Stage:**", email["stage"])

                if email["cc"]:
                    st.write("**CC:**", email["cc"])

                st.write(
                    "**Item IDs:**",
                    ", ".join(email["item_ids"])
                )

                st.write("**Subject:**", email["subject"])

                st.text_area(
                    "Approved Message",
                    value=email["body"],
                    height=250,
                    disabled=True,
                    key=f"approved_{draft_key}"
                )

    else:
        st.info("No emails approved yet.")

    st.divider()

    # ==========================================
    # DATA QUALITY CHECKS
    # ==========================================

    st.header("⚠️ Data Quality Checks")

    issues = validate_register(
        register,
        contacts
    )

    if issues.empty:
        st.success("No data quality issues detected.")

    else:
        st.warning(
            f"{len(issues)} data quality issues found."
        )

        st.dataframe(
            issues,
            use_container_width=True
        )

    st.divider()

    # ==========================================
    # EXPORT UPDATED EXCEL
    # ==========================================

    st.header("📥 Export Updated Excel")

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        register.to_excel(
            writer,
            sheet_name="Register",
            index=False
        )

        contacts.to_excel(
            writer,
            sheet_name="Contacts",
            index=False
        )

        settings.to_excel(
            writer,
            sheet_name="Settings",
            index=False
        )

    st.download_button(
        label="📥 Download Updated Excel",
        data=output.getvalue(),
        file_name="updated_outstanding_items.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

else:

    st.info(
        "👆 Upload your Excel file to start tracking outstanding items."
    )