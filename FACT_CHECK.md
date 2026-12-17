# Fact check: provider data against SEC filings

Checked on 16 December 2026. The source of truth is each company's own 10-K and 10-Q filings, read through the SEC's public XBRL data (data.sec.gov). Last 12 months = latest annual figure + this year to date − last year to date. All four companies report under US GAAP, so the filings and the provider describe the same accounts.

## 1. Raw figures

| Company (12 months to) | Figure | Provider (Yahoo) | SEC filings | Result |
|---|---|---|---|---|
| Apple (26 Sep 2026) | Revenue | $478.83bn | $478.83bn | Match |
| | Net income | $132.18bn | $132.18bn | Match |
| | Operating cash flow | $145.10bn | $145.10bn | Match |
| | **Ready-made free cash flow** | **$105.66bn** | **$136.06bn** (145.10 − 9.04) | **Different measure (levered)** |
| Microsoft (30 Sep 2026) | Revenue | $346.44bn | $346.44bn | Match |
| | Net income | $142.63bn | $142.63bn | Match |
| | Operating cash flow | $195.88bn | $195.88bn | Match |
| | **Ready-made free cash flow** | **$2.99bn** | **$59.96bn** (195.88 − 135.92) | **Different measure (levered)** |
| Coca-Cola (2 Oct 2026) | Revenue | $51.05bn | $51.05bn | Match |
| | Net income | $14.63bn | $14.63bn | Match |
| | Operating cash flow | $16.23bn | $16.23bn | Match |
| | **Ready-made free cash flow** | **$4.35bn** | **$14.28bn** (16.23 − 1.95) | **Different measure (levered)** |
| PepsiCo (5 Sep 2026) | Revenue | $98.24bn | $98.24bn | Match |
| | Net income | $10.90bn | $10.90bn | Match |
| | Operating cash flow | $14.57bn | $14.57bn | Match |
| NVIDIA (25 Oct 2026) | Revenue, net income, operating cash flow | Match | | Match |
| | Quarterly statements | Latest quarter missing | Filed | Out of date: the screener falls back to the last full year and flags it |

## 2. The screener's own ratios against ratios worked out from the filings

| Company | Ratio | Screener | From SEC filings | Result |
|---|---|---|---|---|
| Apple | Gross margin | 48.79% | 48.79% | Match |
| | Operating margin | 33.01% | 33.01% | Match |
| | Return on equity | 117.92% | 117.92% | Match |
| | Current ratio | 1.02 | 1.023 | Match |
| Microsoft | Gross margin | 67.66% | 67.66% | Match |
| | Operating margin | 47.10% | 47.10% | Match |
| | Return on equity | 30.31% | 30.31% | Match |
| | Current ratio | 1.22 | 1.225 | Match |
| Coca-Cola | Gross margin | 62.32% | 62.32% | Match |
| | **Operating margin** | **32.11%** | **30.04%** | **Provider's operating income line is about $1bn higher than the filed figure** |
| | Return on equity | 39.14% | 39.14% | Match |
| | Current ratio | 1.38 | 1.377 | Match |
| PepsiCo | Gross margin | 54.17% | 54.17% | Match |
| | Operating margin | 15.32% | 15.32% | Match |
| | Return on equity | 48.88% | 48.88% | Match |
| | Current ratio | 0.94 | 0.943 | Match |

**Why the free cash flow figures differ (checked 16 Dec 2026):** the provider's statistics page for Coca-Cola shows "Operating Cash Flow (ttm) 16.23B" and "Levered Free Cash Flow (ttm) 4.35B". The $4.35bn in the `freeCashflow` field is therefore levered free cash flow, not operating cash flow minus capital expenditure. The provider does not publish its levered formula. It is not a US GAAP against IFRS difference: these companies and their filings are all US GAAP.

## What changed because of this

- No ready-made ratio is used. Every ratio is worked out from statement lines, with the formula in the code.
- The provider's own ratios are kept only to compare against, and any gap over 5% is listed.
- Out-of-date quarterly statements are detected, and the screener says which period it used.

## Still open

- Coca-Cola's operating income on Yahoo is about $1bn above the filed figure, most likely because some costs are classified differently. Not yet traced to the exact line.
- Share prices and market values come from the market, not the accounts, so they can't be checked this way.
