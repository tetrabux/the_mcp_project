from pathlib import Path

from mcp.server.fastmcp import FastMCP

from mcp_shop_server.db import get_connection

DOCS_DIR = Path(__file__).parent.parent.parent / "docs"

mcp = FastMCP("shop")


@mcp.tool()
def get_orders_by_customer(customer_id: int) -> str:
    """Look up the order history for one customer in the shop database.

    customer_id is the customer's numeric id in the customers table (not an
    order id). Returns one line per order as
    "item, amount, status, order_date" (amount in USD, status is one of
    delivered/shipped/cancelled), or a message saying no orders were found if
    the customer has none.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT item, amount, status, order_date FROM orders WHERE customer_id = ?",
            (customer_id,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return f"No orders found for customer {customer_id}."

    lines = []
    for row in rows:
        item, amount, status, order_date = row
        lines.append(f"{item}, {amount:.2f}, {status}, {order_date}")

    return "\n".join(lines)

@mcp.tool()
def get_customer_by_id(customer_id: int) -> str:
    """Look up the custmer deatils using CUstomer ID.

    customer_id is the customer's numeric id in the customers table (not an
    order id). Return one line per ID as "id, name, email, signupdate" or saying invaild customer ID
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM customers WHERE id = ?",
            (customer_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return f"Invaild customer id: {customer_id}"

    id, name, email, signup_date = row
    line = f"{id}, {name}, {email}, {signup_date}"

    return line



@mcp.tool()
def lookup(id):
    """gets stuff"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT name, email FROM customers WHERE id = ?", (id,)
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return "not found"
    return f"{row[0]}, {row[1]}"


@mcp.resource("schema://orders")
def get_orders_schema() -> str:
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(orders)").fetchall()
    finally:
        conn.close()

    lines = [f"{row[1]} {row[2]}" for row in rows]
    return "\n".join(lines)


@mcp.resource("doc://policy/refunds")
def get_refunds_policy() -> str:
    return (DOCS_DIR / "refunds_policy.md").read_text()

@mcp.prompt()
def summarize_customer(customer_id: int) -> str:
    instructions = f"look up the {customer_id} order history via get_orders_by_customer and produce a short summary"
    return instructions



def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
