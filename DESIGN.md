# Design

## 1. How the system works

```text
Bank CSV + Card JSON
        ↓
      app.py
        ↓
     SQLite
        ↓
   Backend API
        ↓
   index.html
        ↓
   Dashboard
```

- `app.py` reads and processes the two files.
- SQLite stores the transactions.
- `index.html` displays the dashboard.
- The API connects the frontend and backend.

## 2. Data handling

- Removed duplicate transactions.
- Calculated one missing amount using the balance difference.
- Excluded credit card bill payments to avoid double counting.
- Added a rule to include the annual bonus in income.

## 3. My design decisions

1. **SQLite:** Easy to use and no separate server needed.
2. **Python:** Simple backend with fewer dependencies.
3. **Keyword rules:** Automatically categorise transactions.
4. **Separate correction table:** Keeps category changes even after reloading data.
5. **Paise:** Stores money as whole numbers to avoid rounding issues.

## 4. Assumptions

- Currency is INR.
- Own transfers and investments are not expenses.
- Refunds reduce expenses.
- Used the provided design mainly for visual inspiration.

## 5. Limitations

- No login system yet.
- Some transactions may get the wrong category.
- No automated UI testing.
- Category changes may be lost if free hosting storage is not persistent.
