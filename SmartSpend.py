import gradio as gr
import json
import math
import os

FILE_NAME = "smartspend_records.json"


class ExpenseTracker:

    def __init__(self, student_name, student_id, monthly_budget):
        self.student_details = (student_name, student_id)
        self.monthly_budget = monthly_budget
        self.expenses = []

    def add_expense(self, expense_name, category, amount):
        self.expenses.append({
            "expense_name": expense_name,
            "category": category,
            "amount": amount
        })

    def calculate_total(self):
        total = 0.0
        for expense in self.expenses:
            total += expense["amount"]
        return total

    def calculate_balance(self):
        return self.monthly_budget - self.calculate_total()

    def display_expenses(self):
        return [
            [e["expense_name"], e["category"], f'{e["amount"]:.2f}']
            for e in self.expenses
        ]

    def display_summary(self):
        total = self.calculate_total()
        balance = self.calculate_balance()
        if balance > 0:
            status = "Within budget"
        elif balance == 0:
            status = "Budget fully used"
        else:
            status = f"Over budget by AED {abs(balance):.2f}"

        return (
            "SMARTSPEND - STUDENT EXPENSE TRACKER\n"
            f"Student: {self.student_details[0]}\n"
            f"Student ID: {self.student_details[1]}\n"
            f"Monthly budget: AED {self.monthly_budget:.2f}\n\n"
            f"Total expenses: AED {total:.2f}\n"
            f"Remaining budget: AED {balance:.2f}\n"
            f"Budget status: {status}"
        )

    def to_dictionary(self):
        return {
            "student_name": self.student_details[0],
            "student_id": self.student_details[1],
            "monthly_budget": self.monthly_budget,
            "expenses": self.expenses
        }

    @classmethod
    def from_dictionary(cls, record):
        tracker = cls(
            record["student_name"],
            record["student_id"],
            float(record["monthly_budget"])
        )
        tracker.expenses = record.get("expenses", [])
        return tracker


def read_records():
    if not os.path.exists(FILE_NAME):
        return {}
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        raise gr.Error("Unable to read the saved JSON records.")


def start_tracker(student_name, student_id, budget_text):
    student_name = student_name.strip().title()
    student_id = student_id.strip().upper()

    if not student_name or not student_id:
        raise gr.Error("Enter both the student name and student ID.")

    try:
        budget = float(budget_text)
    except (ValueError, TypeError):
        raise gr.Error("Enter a valid monthly budget.")

    if not math.isfinite(budget) or budget <= 0:
        raise gr.Error("Enter a monthly budget greater than zero.")

    tracker = ExpenseTracker(student_name, student_id, budget)
    return (
        tracker,
        f"{student_name} ({student_id})",
        [],
        "",
        "Tracking started successfully."
    )


def add_expense(tracker, expense_name, category, amount_text):
    if tracker is None:
        raise gr.Error("Start tracking before adding an expense.")

    expense_name = expense_name.strip()
    if not expense_name:
        raise gr.Error("Enter the expense name.")
    if not category:
        raise gr.Error("Select an expense category.")

    try:
        amount = float(amount_text)
    except (ValueError, TypeError):
        raise gr.Error("Enter a valid expense amount, for example 10.50.")

    if not math.isfinite(amount) or amount <= 0:
        raise gr.Error("Enter an expense amount greater than zero.")

    tracker.add_expense(expense_name.title(), category, amount)
    return (
        tracker,
        tracker.display_expenses(),
        "",
        f"{expense_name.title()} added successfully.",
        "",
        ""
    )


def show_summary(tracker):
    if tracker is None:
        raise gr.Error("Start tracking before viewing the summary.")
    if len(tracker.expenses) == 0:
        raise gr.Error("Add at least one expense before viewing the summary.")
    return tracker, tracker.display_summary(), "Summary updated."


def save_records(tracker):
    if tracker is None:
        raise gr.Error("Start tracking before saving records.")

    records = read_records()
    student_id = tracker.student_details[1]
    records[student_id] = tracker.to_dictionary()

    try:
        with open(FILE_NAME, "w", encoding="utf-8") as file:
            json.dump(records, file, indent=4)
    except OSError:
        raise gr.Error("Unable to save the records.")

    return f"Records saved successfully for {student_id}."


def load_records(student_id):
    student_id = student_id.strip().upper()
    if not student_id:
        raise gr.Error("Enter the student ID to load records.")

    records = read_records()
    if student_id not in records:
        raise gr.Error("No saved record found for this student ID.")

    tracker = ExpenseTracker.from_dictionary(records[student_id])
    active_student = (
        f"{tracker.student_details[0]} ({tracker.student_details[1]})"
    )
    summary = tracker.display_summary() if tracker.expenses else ""

    return (
        tracker,
        active_student,
        f"{tracker.monthly_budget:.2f}",
        tracker.display_expenses(),
        summary,
        f"Records loaded successfully for {student_id}."
    )


with gr.Blocks(
    title="SmartSpend - Student Expense Tracker",
    theme=gr.themes.Soft(primary_hue="teal", neutral_hue="slate")
) as demo:

    tracker_state = gr.State()

    gr.Markdown("# SmartSpend - Student Expense Tracker")
    gr.Markdown("Track your spending and manage your monthly budget.")

    with gr.Row():
        with gr.Column():
            gr.Markdown("### Student details")
            student_name = gr.Textbox(label="Student name")
            student_id = gr.Textbox(label="Student ID")
            monthly_budget = gr.Textbox(label="Monthly budget (AED)")
            start_button = gr.Button("Start tracking", variant="primary")

            gr.Markdown("### Add an expense")
            expense_name = gr.Textbox(label="Expense name")
            category = gr.Dropdown(
                ["Food", "Transport", "Study", "Shopping", "Other"],
                label="Category",
                value="Food"
            )
            amount_text = gr.Textbox(label="Amount (AED)")
            add_button = gr.Button("Add expense")
            summary_button = gr.Button("Show summary", variant="primary")

            gr.Markdown("### Save and load")
            save_button = gr.Button("Save records")
            load_student_id = gr.Textbox(label="Student ID to load")
            load_button = gr.Button("Load records")

        with gr.Column():
            gr.Markdown("### Expense dashboard")
            active_student = gr.Textbox(label="Active student", interactive=False)
            expenses_table = gr.Dataframe(
                headers=["Expense", "Category", "Amount (AED)"],
                datatype=["str", "str", "str"],
                value=[],
                interactive=False,
                label="Expense history"
            )
            summary = gr.Textbox(
                label="Monthly summary",
                lines=8,
                interactive=False
            )
            status = gr.Textbox(label="Status", interactive=False)

    start_button.click(
        start_tracker,
        inputs=[student_name, student_id, monthly_budget],
        outputs=[tracker_state, active_student, expenses_table, summary, status]
    )

    add_button.click(
        add_expense,
        inputs=[tracker_state, expense_name, category, amount_text],
        outputs=[
            tracker_state, expenses_table, summary, status,
            expense_name, amount_text
        ]
    )

    summary_button.click(
        show_summary,
        inputs=[tracker_state],
        outputs=[tracker_state, summary, status]
    )

    save_button.click(
        save_records,
        inputs=[tracker_state],
        outputs=[status]
    )

    load_button.click(
        load_records,
        inputs=[load_student_id],
        outputs=[
            tracker_state, active_student, monthly_budget,
            expenses_table, summary, status
        ]
    )

demo.launch()
