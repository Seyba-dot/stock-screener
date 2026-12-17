# Stock screener built from the financial statements

A Python screener that works out every ratio **itself**, with the formula written in the code, from the three financial statements. The only market figure it uses is the share price. It then checks its answers against the ratios the data provider publishes, and raises flags: questions worth investigating, never buy or sell calls.

## The problem I found, and what I did about it

I first built the screener on the data provider's ready-made figures. When I checked them against the companies' own SEC filings, most matched exactly, but **free cash flow did not**:

| Company | Provider's free cash flow | From the filings (operating cash flow − capital expenditure) |
|---|---|---|
| Microsoft | $3.0bn | $60.0bn |
| Coca-Cola | $4.3bn | $14.3bn |
| Apple | $105.7bn | $136.1bn |

The reason: the provider's field is named `freeCashflow`, but its own statistics page labels the same number **Levered Free Cash Flow**, a narrower measure that takes off more than capital expenditure. The provider does not publish its exact formula. A screen built on it would have told me Coca-Cola turns only 30% of its profit into cash, when the filings show 98%.

**What I changed:** the screener no longer trusts any ready-made ratio. It takes the raw lines from the statements, applies the formulas itself, and compares its answers with the provider's (recalculation, a standard audit procedure). Any gap over 5% is listed for a person to look at. Full details are in [FACT_CHECK.md](FACT_CHECK.md).

## The formulas

| Ratio | Formula | Statement |
|---|---|---|
| Gross margin | gross profit ÷ revenue | Income statement |
| Operating margin | operating profit ÷ revenue | Income statement |
| Net margin | net income ÷ revenue | Income statement |
| Return on equity | net income ÷ shareholders' equity | Income statement + balance sheet |
| Current ratio | current assets ÷ current liabilities | Balance sheet |
| Quick ratio | (current assets − inventory) ÷ current liabilities | Balance sheet |
| Gearing | total debt ÷ equity | Balance sheet |
| Interest cover | operating profit ÷ interest expense | Income statement |
| Net debt ÷ EBITDA | (debt − cash) ÷ (operating profit + depreciation) | All three |
| Free cash flow | operating cash flow − capital expenditure | Cash flow statement |
| Cash conversion | free cash flow ÷ net income | Cash flow + income statement |
| Revenue growth | this year's revenue ÷ last year's − 1 | Income statement |
| P/E | share price ÷ (net income ÷ shares) | Market price + statements |
| EV/EBITDA | (market value + net debt) ÷ EBITDA | Market price + statements |

Income statement and cash flow figures cover the **last 12 months** (the last four quarters added up). If the quarters are missing or out of date, the screener uses the last full year and says so. UK companies report half-yearly, so they always use the full year.

## Flags (questions, not answers)

- Less than 60% of profit turned into free cash flow
- A loss, a P/E above 50, net debt above 3 times EBITDA, or interest cover below 3
- Current ratio below 1
- Falling revenue
- Accounts and share price in different currencies (valuation skipped rather than mixed)
- Quarterly statements out of date

## Run it

```bash
pip install -r requirements.txt
python screener.py                  # default list
python screener.py AAPL KO TSCO.L   # your own list
```

It prints one column per company and saves `screener_output.csv`.

## Example (16 December 2026, 12 months to 30 September 2026)

```
                     AAPL     MSFT     KO       PEP
gross margin %       48.79    67.66    62.32    54.17
net margin %         27.60    41.17    28.65    11.09
current ratio        1.02     1.22     1.38     0.94
cash conversion %    102.94   42.04    97.63    96.10
P/E                  36.03    21.99    27.44    17.18
flags                none     Only 42% of profit became free cash flow
```

Microsoft's low cash conversion is real: its filings show about $136bn of capital expenditure in the last year, which took most of its operating cash.

## Limits

- Free Yahoo Finance data, through the unofficial yfinance package. It is good for large US companies and patchier for others. The statement lines themselves can differ from the filings (see the Coca-Cola operating profit note in FACT_CHECK.md).
- **US GAAP and IFRS are not like for like.** Under IFRS 16, lease repayments sit in financing cash flow, while US GAAP keeps operating lease payments in operating cash flow. An IFRS company (Tesco) can therefore show higher free cash flow than a similar US GAAP company.
- A screen only says where to look. The judgement still comes from reading the annual report.
- Not investment advice.
