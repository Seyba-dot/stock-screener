"""
Stock screener built from the financial statements
==================================================
Every ratio is worked out here, with the formula written in the code, from the
three financial statements: income statement, balance sheet and cash flow
statement. The only market figure used is the share price.

It then checks its own answers against the ratios the data provider publishes
(recalculation, a standard audit procedure) and raises flags: questions worth
investigating, never buy or sell calls.

Data: free Yahoo Finance data through the yfinance package.
Run:  pip install -r requirements.txt
      python screener.py                 (default list)
      python screener.py AAPL KO TSCO.L
"""

import sys
from datetime import date

import pandas as pd
import yfinance as yf

TICKERS = ["AAPL", "MSFT", "NVDA", "KO", "PEP", "TSCO.L"]
TOLERANCE = 0.05     # our ratio may differ from the provider's by up to 5% before we flag it
STALE_DAYS = 120     # quarterly statements older than this are treated as out of date


# ----------------------------------------------------------------------
# 1. GET THE STATEMENTS
# ----------------------------------------------------------------------
def line(statement, *names):
    """One line of a statement, trying each name in turn (providers label lines differently)."""
    for n in names:
        if n in statement.index:
            return statement.loc[n]
    return None


def last_12_months(stock):
    """Income statement and cash flow figures for the last 12 months.

    Uses the last four quarters added together if they are up to date and
    complete. Otherwise falls back to the latest full year (UK companies, for
    example, report half-yearly, so there are no quarters to add up).
    """
    q_is, q_cf = stock.quarterly_income_stmt, stock.quarterly_cashflow
    if not q_is.empty and not q_cf.empty and len(q_is.columns) >= 4 and len(q_cf.columns) >= 4:
        latest = q_is.columns[0].date()
        same_quarters = list(q_is.columns[:4]) == list(q_cf.columns[:4])
        if (date.today() - latest).days <= STALE_DAYS and same_quarters:
            flows = pd.concat([q_is.iloc[:, :4], q_cf.iloc[:, :4]])
            # add up the four quarters, but only for lines that have all four
            return flows[flows.notna().all(axis=1)].sum(axis=1), f"12 months to {latest}"
    a_is, a_cf = stock.income_stmt, stock.cashflow
    flows = pd.concat([a_is.iloc[:, 0], a_cf.iloc[:, 0]])
    note = f"year to {a_is.columns[0].date()}"
    if not q_is.empty and (date.today() - q_is.columns[0].date()).days > STALE_DAYS:
        note += " (quarterly statements out of date)"
    return flows, note


def get_figures(ticker):
    """Pull the raw figures from the statements. Every value is a plain number or None."""
    stock = yf.Ticker(ticker)
    info = stock.info
    flows, basis = last_12_months(stock)
    flows = flows[~flows.index.duplicated()]
    bs = stock.quarterly_balance_sheet if not stock.quarterly_balance_sheet.empty else stock.balance_sheet
    bal = bs.iloc[:, 0]                      # latest balance sheet
    annual = stock.income_stmt

    def f(series, *names):
        """The first of these lines that the statement has, as a number (None if missing)."""
        for n in names:
            if n in series.index:
                return None if pd.isna(series[n]) else float(series[n])
        return None

    revenue_now = line(annual, "Total Revenue", "Operating Revenue")
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if price and info.get("currency") == "GBp":
        price = price / 100                 # London prices are quoted in pence; accounts are in pounds
    return {
        "name": info.get("shortName", ticker),
        "basis": basis,
        "balance_date": str(bs.columns[0].date()),
        "accounts_currency": info.get("financialCurrency"),
        "price_currency": (info.get("currency") or "").upper(),
        "price": price,
        # income statement
        "revenue": f(flows, "Total Revenue", "Operating Revenue"),
        "gross_profit": f(flows, "Gross Profit"),
        "operating_profit": f(flows, "Operating Income", "EBIT"),
        "interest_expense": f(flows, "Interest Expense", "Interest Expense Non Operating"),
        "net_income": f(flows, "Net Income Common Stockholders", "Net Income"),
        # cash flow statement
        "depreciation": f(flows, "Depreciation And Amortization", "Depreciation Amortization Depletion", "Reconciled Depreciation"),
        "operating_cash_flow": f(flows, "Operating Cash Flow"),
        "capex": f(flows, "Capital Expenditure"),   # shown as a negative number
        # balance sheet
        "current_assets": f(bal, "Current Assets"),
        "current_liabilities": f(bal, "Current Liabilities"),
        "inventory": f(bal, "Inventory") or 0.0,
        "cash": f(bal, "Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"),
        "debt": f(bal, "Total Debt"),
        "equity": f(bal, "Stockholders Equity", "Common Stock Equity"),
        "shares": f(bal, "Ordinary Shares Number", "Share Issued"),
        # growth: latest full year against the year before
        "revenue_last_year": None if revenue_now is None or len(revenue_now) < 2 else float(revenue_now.iloc[0]),
        "revenue_year_before": None if revenue_now is None or len(revenue_now) < 2 else float(revenue_now.iloc[1]),
        # the provider's own ratios, used ONLY to check ours
        "theirs": {"P/E": info.get("trailingPE"), "net margin": info.get("profitMargins"),
                   "current ratio": info.get("currentRatio"), "free cash flow": info.get("freeCashflow")},
    }


# ----------------------------------------------------------------------
# 2. THE FORMULAS
# ----------------------------------------------------------------------
def div(a, b):
    """a ÷ b, or None if either is missing or b is zero."""
    return None if a is None or b is None or b == 0 else a / b


def ratios(x):
    r = {}
    # Profitability
    r["gross margin"] = div(x["gross_profit"], x["revenue"])                    # gross profit ÷ revenue
    r["operating margin"] = div(x["operating_profit"], x["revenue"])            # operating profit ÷ revenue
    r["net margin"] = div(x["net_income"], x["revenue"])                        # net income ÷ revenue
    r["ROE"] = div(x["net_income"], x["equity"])                                # net income ÷ shareholders' equity
    # Liquidity
    r["current ratio"] = div(x["current_assets"], x["current_liabilities"])     # current assets ÷ current liabilities
    quick_assets = None if x["current_assets"] is None else x["current_assets"] - x["inventory"]
    r["quick ratio"] = div(quick_assets, x["current_liabilities"])              # (current assets − inventory) ÷ current liabilities
    # Debt
    r["gearing"] = div(x["debt"], x["equity"])                                  # total debt ÷ equity
    r["interest cover"] = div(x["operating_profit"], abs(x["interest_expense"]) if x["interest_expense"] else None)
    ebitda = None if x["operating_profit"] is None or x["depreciation"] is None else x["operating_profit"] + x["depreciation"]
    net_debt = None if x["debt"] is None or x["cash"] is None else x["debt"] - x["cash"]
    r["net debt ÷ EBITDA"] = div(net_debt, ebitda)
    # Cash
    fcf = None if x["operating_cash_flow"] is None or x["capex"] is None else x["operating_cash_flow"] + x["capex"]
    r["free cash flow"] = fcf                                                   # operating cash flow − capital expenditure
    r["cash conversion"] = div(fcf, x["net_income"])                            # free cash flow ÷ net income
    # Growth
    r["revenue growth"] = None if div(x["revenue_last_year"], x["revenue_year_before"]) is None \
        else x["revenue_last_year"] / x["revenue_year_before"] - 1              # this year ÷ last year − 1
    # Valuation (the only place the share price is used)
    same_currency = x["accounts_currency"] and x["accounts_currency"].upper() == x["price_currency"]
    eps = div(x["net_income"], x["shares"])                                     # earnings per share
    market_cap = None if not same_currency or x["price"] is None or x["shares"] is None else x["price"] * x["shares"]
    r["EPS"] = eps
    r["P/E"] = div(x["price"], eps) if same_currency else None                  # share price ÷ EPS
    r["EV/EBITDA"] = None if market_cap is None or net_debt is None else div(market_cap + net_debt, ebitda)
    return r


# ----------------------------------------------------------------------
# 3. CHECKS AND FLAGS
# ----------------------------------------------------------------------
def recalculation_check(x, r):
    """Our figure against the provider's. Big gaps are listed for a human to look at."""
    gaps = []
    for name, theirs in x["theirs"].items():
        ours = r.get(name)
        if ours is None or theirs is None or theirs == 0:
            continue
        gap = abs(ours - theirs) / abs(theirs)
        if gap > TOLERANCE:
            fmt = (lambda v: f"{v / 1e9:,.1f}bn") if name == "free cash flow" else (lambda v: f"{v:.2f}")
            gaps.append(f"{name}: ours {fmt(ours)}, provider {fmt(theirs)}")
    return gaps


def flags(x, r):
    """Questions worth investigating. A flag is not a verdict."""
    q = []
    if r["cash conversion"] is not None and x["net_income"] and x["net_income"] > 0 and r["cash conversion"] < 0.6:
        q.append(f"Only {r['cash conversion']:.0%} of profit became free cash flow: where did the cash go?")
    if x["net_income"] is not None and x["net_income"] < 0:
        q.append("Loss-making: is there a clear path to profit?")
    if r["P/E"] is not None and r["P/E"] > 50:
        q.append(f"P/E of {r['P/E']:.0f}: what growth is the price assuming?")
    if r["net debt ÷ EBITDA"] is not None and r["net debt ÷ EBITDA"] > 3:
        q.append(f"Net debt {r['net debt ÷ EBITDA']:.1f}x EBITDA: can the debt be serviced?")
    if r["interest cover"] is not None and r["interest cover"] < 3:
        q.append(f"Interest cover {r['interest cover']:.1f}x: thin")
    if r["current ratio"] is not None and r["current ratio"] < 1:
        q.append(f"Current ratio {r['current ratio']:.2f}: short-term debts exceed short-term assets")
    if r["revenue growth"] is not None and r["revenue growth"] < 0:
        q.append(f"Revenue fell {abs(r['revenue growth']):.0%}: one-off or a trend?")
    if r["P/E"] is None and x["accounts_currency"] and x["accounts_currency"].upper() != x["price_currency"]:
        q.append(f"Accounts in {x['accounts_currency']}, shares priced in {x['price_currency']}: valuation skipped")
    if "out of date" in x["basis"]:
        q.append("Latest quarterly statements missing: figures are from the last full year")
    return q


# ----------------------------------------------------------------------
# 4. RUN
# ----------------------------------------------------------------------
PCT = ["gross margin", "operating margin", "net margin", "ROE", "cash conversion", "revenue growth"]
SHOW = ["gross margin", "operating margin", "net margin", "ROE", "current ratio", "quick ratio", "gearing",
        "interest cover", "net debt ÷ EBITDA", "cash conversion", "revenue growth", "P/E", "EV/EBITDA"]


def screen(tickers):
    rows = []
    for t in tickers:
        try:
            x = get_figures(t)
        except Exception as e:  # one bad ticker should not stop the rest
            rows.append({"ticker": t, "flags": f"Could not get data: {e}"})
            continue
        r = ratios(x)
        row = {"ticker": t, "name": x["name"], "period": x["basis"]}
        for k in SHOW:
            v = r[k]
            row[k + (" %" if k in PCT else "")] = None if v is None else round(v * 100 if k in PCT else v, 2)
        row["free cash flow bn"] = None if r["free cash flow"] is None else round(r["free cash flow"] / 1e9, 2)
        row["provider differs"] = " | ".join(recalculation_check(x, r)) or "no"
        row["flags"] = " | ".join(flags(x, r)) or "none (still read the annual report)"
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    table = screen(sys.argv[1:] or TICKERS)
    pd.set_option("display.max_columns", None, "display.width", 250, "display.max_colwidth", 80)
    print(table.T.to_string(header=False))   # one column per company reads better than one very wide row
    table.to_csv("screener_output.csv", index=False)
    print("\nSaved to screener_output.csv")
