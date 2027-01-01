import psycopg
from opentelemetry import trace

tracer = trace.get_tracer("faultline")

def run(sql, params=None):
    # the span covers connecting too, so a stopped database shows up in traces
    with tracer.start_as_current_span("postgres " + sql.split()[0],
                                      kind=trace.SpanKind.CLIENT,
                                      attributes={"db.system": "postgresql"}):
        with psycopg.connect() as conn:
            conn.execute(sql, params)

def init_db():
    run("""CREATE TABLE IF NOT EXISTS orders (
        id uuid PRIMARY KEY,
        amount integer NOT NULL,
        status text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now())""")

def create_order(order_id, amount):
    run("INSERT INTO orders (id, amount, status) VALUES (%s, %s, 'pending')",
        (order_id, amount))

def set_status(order_id, status):
    run("UPDATE orders SET status = %s WHERE id = %s", (status, order_id))