from __future__ import annotations
from .audit import log_audit
from .errors import ConflictError, NotFoundError, ValidationError
from .utils import round_money
from .validation import require_text, validate_non_negative

class PartsService:
    def __init__(self, db): self.db = db
    def create(self, sku, name, quantity_on_hand=0, reorder_level=0, unit_cost=0):
        sku = require_text(sku,"sku",50).upper()
        if self.db.query_one("SELECT id FROM parts WHERE sku=?", (sku,)):
            raise ConflictError(f"sku {sku} already exists")
        if int(quantity_on_hand) < 0 or int(reorder_level) < 0:
            raise ValidationError("quantities cannot be negative")
        cur = self.db.execute("""INSERT INTO parts(sku,name,quantity_on_hand,reorder_level,unit_cost)
            VALUES(?,?,?,?,?)""", (sku, require_text(name,"name"), int(quantity_on_hand),
            int(reorder_level), validate_non_negative(unit_cost,"unit_cost")))
        row = self.get(cur.lastrowid)
        log_audit(self.db,"part",row["id"],"created",sku)
        return row
    def get(self, part_id):
        row = self.db.query_one("SELECT * FROM parts WHERE id=?", (int(part_id),))
        if not row: raise NotFoundError(f"part {part_id} not found")
        return {**row, "needs_reorder": row["quantity_on_hand"] <= row["reorder_level"],
                "stock_value": round_money(row["quantity_on_hand"] * row["unit_cost"])}
    def list(self):
        return [self.get(r["id"]) for r in self.db.query("SELECT id FROM parts ORDER BY sku")]
    def adjust_stock(self, part_id, delta):
        part = self.get(part_id)
        new_qty = part["quantity_on_hand"] + int(delta)
        if new_qty < 0: raise ValidationError("stock cannot go below zero")
        self.db.execute("UPDATE parts SET quantity_on_hand=? WHERE id=?", (new_qty, part_id))
        log_audit(self.db,"part",part_id,"stock_adjusted",delta)
        return self.get(part_id)
    def use_part(self, part_id, quantity=1): return self.adjust_stock(part_id, -abs(int(quantity)))
    def receive(self, part_id, quantity): return self.adjust_stock(part_id, abs(int(quantity)))
    def low_stock(self): return [p for p in self.list() if p["needs_reorder"]]
    def reorder_suggestions(self, target_multiplier=3):
        out = []
        for p in self.low_stock():
            suggested = max(p["reorder_level"] * target_multiplier - p["quantity_on_hand"], 1)
            out.append({**p, "suggested_order_qty": suggested,
                        "estimated_cost": round_money(suggested * p["unit_cost"])})
        return out
    def inventory_value(self): return round_money(sum(p["stock_value"] for p in self.list()))
