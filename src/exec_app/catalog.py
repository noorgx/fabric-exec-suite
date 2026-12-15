"""What text-to-SQL may see: gold tables and columns, described for the model. Nothing else is queryable."""

TABLES = {
    "fact_sales": ("Order lines. Amounts in USD.", {
        "OrderKey": "order id", "LineNumber": "line within the order", "OrderDate": "date", "DeliveryDate": "date",
        "CustomerKey": "-> dim_customer", "StoreKey": "-> dim_store", "ProductKey": "-> dim_product", "Quantity": "units",
        "SalesAmount": "net sales USD", "CostAmount": "cost USD", "DiscountAmount": "discount USD", "CurrencyCode": "order currency",
        "DeliveryDays": "days from order to delivery", "OrderYear": "year of OrderDate"}),
    "fact_budget": ("Monthly budget by customer market and product category.", {
        "MarketCode": "-> dim_market.CountryCode", "Category": "-> dim_category", "MonthStart": "first day of month", "BudgetAmount": "USD"}),
    "dim_customer": ("Customers (no personal data).", {
        "CustomerKey": "key", "City": "", "State": "", "CountryCode": "customer market, -> dim_market", "Country": "", "Continent": "",
        "Gender": "", "Occupation": "", "AgeBand": "18-24, 25-34, 35-49, 50-64, 65+"}),
    "dim_market": ("Customer markets.", {"CountryCode": "AU CA DE FR GB IT NL US", "Country": "", "Continent": ""}),
    "dim_product": ("Products.", {"ProductKey": "key", "ProductCode": "", "ProductName": "", "Brand": "", "Manufacturer": "", "Color": "",
                                  "Category": "", "Subcategory": "", "ListPrice": "USD", "StandardCost": "USD"}),
    "dim_category": ("Product categories.", {"Category": ""}),
    "dim_store": ("Stores; StoreKey 999999 is the online store.", {
        "StoreKey": "key", "StoreName": "", "CountryCode": "", "Country": "", "State": "", "OpenDate": "", "CloseDate": "",
        "SquareMeters": "", "IsOnline": "boolean", "Status": ""}),
    "dim_date": ("Calendar.", {"Date": "", "Year": "", "Quarter": "Q1..Q4", "YearMonth": "e.g. January 2024", "MonthNumber": "1-12",
                               "Month": "", "MonthStart": "", "DayofWeek": "", "WorkingDay": "boolean"}),
}


def prompt_schema() -> str:
    lines = []
    for t, (desc, cols) in TABLES.items():
        lines.append(f"{t}: {desc}")
        lines += [f"  - {c}{': ' + d if d else ''}" for c, d in cols.items()]
    return "\n".join(lines)
