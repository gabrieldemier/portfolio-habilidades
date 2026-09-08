# expense_tracker.py
import json
from datetime import datetime

def load_expenses():
    try:
        with open('expenses.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_expenses(expenses):
    with open('expenses.json', 'w') as f:
        json.dump(expenses, f, indent=2)

def add_expense():
    category = input("Category: ")
    amount = float(input("Amount: "))
    date = input("Date (YYYY-MM-DD) or press Enter for today: ")
    
    if not date:
        date = datetime.now().strftime('%Y-%m-%d')
    
    expense = {
        'category': category,
        'amount': amount,
        'date': date
    }
    
    expenses = load_expenses()
    expenses.append(expense)
    save_expenses(expenses)
    print("Expense added!")

def view_summary():
    expenses = load_expenses()
    
    if not expenses:
        print("No expenses recorded.")
        return
    
    categories = {}
    for exp in expenses:
        cat = exp['category']
        categories[cat] = categories.get(cat, 0) + exp['amount']
    
    print("\n--- Expense Summary ---")
    for cat, total in categories.items():
        print(f"{cat}: ${total:.2f}")
    print(f"Total: ${sum(categories.values()):.2f}")

def main():
    while True:
        print("\n1. Add Expense")
        print("2. View Summary")
        print("3. Exit")
        
        choice = input("Choose: ")
        
        if choice == '1':
            add_expense()
        elif choice == '2':
            view_summary()
        elif choice == '3':
            break

if __name__ == '__main__':
    main()