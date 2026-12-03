"""Parser för `lldpcli -f json0 show neighbors ports <iface> details`.

json0 har en stabil form: varje nivå är en lista med objekt, och värden ligger som
[{"value": ...}]. Allt text från switchen saneras: det är data från ett främmande nät.
"""

from __future__ import annotations

import json

from dagag.sanitize import clean


def _first(node):
    if isinstance(node, list):
        return node[0] if node else None
    return node


def _value(node, *keys):
    """Går ner i json0-strukturen: _value(chassis, 'name') -> 'sw1'."""
    cur = node
    for key in keys:
        cur = _first(cur)
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    cur = _first(cur)
    if isinstance(cur, dict):
        cur = cur.get("value")
    if isinstance(cur, (str, int, float)):
        return str(cur)
    return None


def parse(text: str) -> dict:
    """{'ok', 'neighbors': [{'interface','via','switch_name','switch_descr','port_id','port_descr','vlan'}]}"""
    try:
        data = json.loads(text or "")
    except json.JSONDecodeError:
        return {"ok": False, "neighbors": []}
    if not isinstance(data, dict):
        return {"ok": False, "neighbors": []}
    neighbors = []
    for block in data.get("lldp") or []:
        if not isinstance(block, dict):
            continue
        for iface in block.get("interface") or []:
            if not isinstance(iface, dict):
                continue
            chassis = iface.get("chassis")
            port = iface.get("port")
            vlans = iface.get("vlan") or []
            vlan = None
            if isinstance(vlans, list):
                pvid = [v for v in vlans if isinstance(v, dict) and v.get("pvid") in (True, "yes", "true")]
                chosen = (pvid or [v for v in vlans if isinstance(v, dict)] or [None])[0]
                if chosen:
                    vlan = clean(chosen.get("vlan-id") or chosen.get("value"), 32) or None
            switch_name = clean(_value(chassis, "name"), 128) or None
            chassis_id_type = clean(_value(chassis, "id", "type"), 16) or None
            if switch_name is None and chassis_id_type == "local":
                # En PC (eller enhet utan sysName) identifierar sig bara med chassis-id av typen local.
                switch_name = clean(_value(chassis, "id"), 128) or None
            neighbors.append({
                "interface": clean(iface.get("name"), 15) or None,
                "via": clean(iface.get("via"), 16) or None,
                "switch_name": switch_name,
                "switch_descr": clean(_value(chassis, "descr"), 128) or None,
                "port_id": clean(_value(port, "id"), 128) or None,
                "port_descr": clean(_value(port, "descr"), 128) or None,
                "vlan": vlan,
            })
    return {"ok": True, "neighbors": neighbors}
