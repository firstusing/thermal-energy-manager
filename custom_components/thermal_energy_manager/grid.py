"""Combine independently measured positive powers or one signed CT power."""
from .core import finite_number

def grid_power(mode, sign, imported, exported, signed):
    result = {"mode": mode, "positive_direction": sign, "import_w": None,
              "export_w": None, "net_w": None, "surplus_w": None, "signed_raw_w": None,
              "status": "Netzmesswerte fehlen oder sind ungültig"}
    if mode == "signed":
        value = finite_number(signed)
        result["signed_raw_w"] = value
        if value is None:
            return result
        if sign not in ("import", "export"):
            result["status"] = "Vorzeichenrichtung CT noch nicht bestätigt"
            return result
        net = value if sign == "import" else -value
        imported, exported = max(0.0, net), max(0.0, -net)
    elif mode == "separate":
        imported, exported = finite_number(imported), finite_number(exported)
        if imported is not None and imported >= 0:
            result["import_w"] = imported
        if exported is not None and exported >= 0:
            result["export_w"] = exported
        if result["import_w"] is None or result["export_w"] is None:
            return result
        net = finite_number(imported - exported)
        if net is None:
            return result
    else:
        result["status"] = "Netzmessmodus unbekannt"
        return result
    result.update(import_w=imported, export_w=exported, net_w=round(net, 2),
                  surplus_w=round(max(0.0, -net), 2), status="Netzleistung berechnet")
    return result
