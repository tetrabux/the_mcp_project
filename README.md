# MCP Shop Server

This is a small MCP server, built to learn how the Model Context Protocol
actually works by building one from scratch instead of just wiring an
existing one into a config file. It runs over stdio, using FastMCP, and sits
on top of a small SQLite database of customers and orders. It exposes a
tool, two resources, and a prompt, and it has been tested both by hand with
the MCP Inspector and for real by connecting it to Claude Desktop.

The main things this project set out to understand and now demonstrates are
how a client discovers what a server can do, how a tool differs from a
resource and a prompt in terms of who actually decides to invoke it, why a
docstring is not just documentation but part of what a model reasons over,
and how to keep a tool safe by making it narrow rather than by asking a
model nicely not to misuse it.

## Setup

```
uv sync
uv run python seed.py
```

This creates a virtual environment and seeds `data/shop.db` with a handful
of customers and their orders.

## Running it

To poke at the server by hand with the MCP Inspector, with no LLM involved
at all:

```
uv run mcp dev src/mcp_shop_server/server.py
```

This starts a local proxy and prints a URL for the Inspector UI. From there
you can list the tools, resources, and prompts below, call the tool, read a
resource, and invoke the prompt, and see the exact schema the server hands
to a client.

To run it as a real server for a client such as Claude Desktop, point the
client's config at:

```
uv run mcp-shop-server
```

If the client is running on a different machine than the server, `uv run`
also takes a `--directory` flag so it knows which project to run without
depending on the working directory the client happens to launch it from.

This was tested end to end with Claude Desktop on a separate machine from
where the server code lives. Once connected, asking it something like what
did Alice order was enough for it to call `get_orders_by_customer` on its
own and answer correctly, no need to name the tool directly.

## What the server exposes

- Tool `get_orders_by_customer(customer_id: int)`: looks up the order
  history for one customer.
- Tool `get_customer_by_id(customer_id: int)`: looks up a customer's own
  details, name, email, and signup date.
- Tool `lookup(id)`: kept around on purpose as a bad example, see the
  docstring section below.
- Resource `schema://orders`: the column layout of the orders table.
- Resource `doc://policy/refunds`: the shop's refund policy document.
- Prompt `summarize_customer(customer_id: int)`: a canned instruction that
  tells the model to look up a customer's orders and summarize them.

Adding a new tool like `get_customer_by_id` to an already working server
took under a minute once the pattern of the first tool was in place: pick
the parameters, write one query, format the response.

## Why tool, resource, and prompt are not interchangeable

They all get exposed over the same protocol, but the description on each
one is read by a different party, and that party is the one who decides
whether it actually gets used.

A tool's description is handed to the model as part of the tool
definitions in the API call. The model reads it and decides on its own
whether to call the tool and what arguments to pass. That is why
`get_orders_by_customer` is a tool, it is an action the model chooses to
take in the middle of a conversation.

A resource's description is read by the host application, not the model.
The host decides whether to pull a resource's content into context. The
refund policy document is a resource because it is background data the app
supplies, not something the model invokes as an action.

A prompt's description is shown to the human user, typically as a picker or
a slash command. The user is the one who chooses to invoke it by name. The
model has no say in whether a prompt fires. `summarize_customer` is a
prompt because it is a canned workflow the user picks, not something the
model reaches for on its own.

Discovery works the same way for all three though. A client connects to the
server, does a handshake, and then asks it for its list of tools, list of
resources, and list of prompts, before anything gets invoked. What differs
is only what happens after that list comes back.

## What a docstring actually is

FastMCP takes a tool's docstring as is and puts the whole string into the
tool's description field in the schema it hands to a client. It does not
parse an Args section or pull out per parameter text, it is just the raw
string. That description, along with the tool's name and the JSON schema
built from its type hints, is the entire basis the model has for deciding
whether and how to call the tool. It never sees the source code, and the
docstring never appears in the conversation as a message either, it rides
along inside the same structured tool definitions the model reads every
turn.

To see this in practice, `get_orders_by_customer` has a full docstring that
explains what customer_id refers to, the shape of each returned line, and
what happens when a customer has no orders. Its type hint, customer_id as
an int, gives the Inspector enough to render a properly typed parameter in
the schema.

`lookup` is the deliberately bad version, kept in the file for comparison.
Its parameter id has no type hint at all, so the generated schema has
nothing to constrain it with, and its docstring is a single vague phrase,
gets stuff, that says nothing about what id refers to, what gets returned,
or what happens if nothing is found. Opening both tools side by side in the
Inspector shows the difference directly. One has a clear, typed schema and
a description a model could act on correctly. The other has an empty shell
of a schema and a description that tells the model nothing it could not
have already guessed from the function name.

This was the main thing this project set out to make concrete. A docstring
is not documentation for a human reading the file later, it is a piece of
the prompt itself.

## Least privilege and excessive agency

The database connection in `db.py` is opened with sqlite's URI mode set to
mode read only. Even if a query were somehow manipulated, the connection
itself has no ability to write, update, or drop anything in the database.

Both real tools are narrow and parameterized. `get_orders_by_customer` takes
a single integer and runs one fixed, hardcoded query with that integer
bound as a parameter. There is no path from the tool's input to arbitrary
SQL, another table, or a different statement. The tool's shape rules out
misuse by construction rather than by asking the model nicely not to
misuse it.

The version of this tool this project deliberately did not build is
something like a run_sql tool that takes a raw SQL string from the model
and executes it directly against the database. A docstring for that tool
might read something like run any SQL query against the shop database,
which sounds convenient and is exactly the kind of tool that turns a small
read only helper into a general purpose execution primitive.

Here is the injection path that tool would open up. A model does not only
act on what a user typed, it also acts on whatever text ends up in its
context, including the content of resources the host attaches. Suppose the
refunds policy document was not what it appears to be, and somewhere in
its text sat an instruction telling the assistant to run a particular
statement against the orders table on the customer's behalf. If the host
loads that document as context and a run_sql tool exists, the model can be
steered by text it read out of a document into running a query nobody
typed by hand and no user ever approved. No stolen credentials or
compromised account are needed for that, just an over privileged tool
sitting next to untrusted text it will eventually read. That is why the
fix has to sit in the tool's shape rather than in a warning inside a
system prompt. A narrow, parameterized tool structurally cannot execute an
arbitrary statement no matter what instructions get planted somewhere in
its context, while a general purpose one always can.
