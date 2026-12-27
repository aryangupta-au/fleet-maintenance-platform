def log_audit(db, entity, entity_id, action, details=""):
    db.execute("INSERT INTO audit_log(entity,entity_id,action,details) VALUES(?,?,?,?)",
               (entity, entity_id, action, str(details)))

def list_audit(db, entity=None, limit=100):
    if entity:
        return db.query("SELECT * FROM audit_log WHERE entity=? ORDER BY id DESC LIMIT ?", (entity, int(limit)))
    return db.query("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (int(limit),))
