"""
xml_handler.py
─────────────────────────────────────────────────────────────────────────────
Generates and saves XML documents for every supply-chain transaction type.

Transaction types
  REQUEST_MACHINE        Customer  → Manufacturer
  QUOTE                  Manufacturer → Customer
  REQUEST_PROTOTYPE      Customer/Manufacturer ↔ Manufacturer/Customer
  REQUEST_DESIGN         Manufacturer → Designer
  SEND_DESIGN            Designer   → Manufacturer
  REQUEST_SUPPLY         Manufacturer → Supplier
  SEND_SUPPLY            Supplier   → Manufacturer
  REQUEST_TRANSPORTATION Supplier/Manufacturer → Transporter
  CONFIRM_SHIPMENT       Transporter → All
  WAREHOUSE_RECEIPT      Warehouse  → All
  DISPATCH_TO_CUSTOMER   Warehouse  → Customer

Each generator returns (request_id, xml_string, saved_file_path).
─────────────────────────────────────────────────────────────────────────────
"""

import os
import uuid
from datetime import datetime
from xml.etree.ElementTree import Element, SubElement, tostring

TRANSACTIONS_DIR = os.path.join("data", "transactions")


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _new_id() -> str:
    return str(uuid.uuid4())


def _add_header(root: Element, tx_type: str, from_user: str,
                from_role: str, to_role: str, request_id: str) -> Element:
    """Attaches a standardised <Header> element to any transaction root."""
    hdr = SubElement(root, "Header")
    SubElement(hdr, "TransactionID").text = request_id
    SubElement(hdr, "Type").text         = tx_type
    SubElement(hdr, "FromUser").text     = from_user
    SubElement(hdr, "FromRole").text     = from_role
    SubElement(hdr, "ToRole").text       = to_role
    SubElement(hdr, "Timestamp").text    = str(datetime.now())
    return hdr


def _pretty(root: Element) -> str:
    """
    Returns an indented XML string.
    Falls back gracefully on Python < 3.9 (no xml.etree indent support).
    """
    try:
        from xml.etree.ElementTree import indent
        indent(root, space="  ")
    except ImportError:
        pass
    return tostring(root, encoding="unicode")


def _save(xml_string: str, filename: str) -> str:
    """Writes the XML document to  data/transactions/<filename>."""
    os.makedirs(TRANSACTIONS_DIR, exist_ok=True)
    path = os.path.join(TRANSACTIONS_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(xml_string)
    return path


# ─── Transaction generators ───────────────────────────────────────────────────

def create_machine_request(from_user: str, machine_type: str,
                           quantity: str, notes: str,
                           request_id: str = None):
    """Customer → Manufacturer: order a machine."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "REQUEST_MACHINE", from_user, "Customer", "Manufacturer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "MachineType").text   = machine_type
    SubElement(body, "Quantity").text      = str(quantity)
    SubElement(body, "SpecialNotes").text  = notes
    SubElement(body, "Status").text        = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"REQ_MACHINE_{rid[:8]}.xml")
    return rid, xml, path


def create_prototype_request(from_user: str, from_role: str,
                             machine_ref: str, description: str,
                             request_id: str = None):
    """Customer or Manufacturer: request/send a prototype for approval."""
    rid  = request_id or _new_id()
    # Direction depends on who is calling:
    #   Customer → Manufacturer  (customer requesting to see prototype)
    #   Manufacturer → Customer  (manufacturer sending prototype for approval)
    to_role = "Manufacturer" if from_role == "Customer" else "Customer"
    root = Element("Transaction")
    _add_header(root, "REQUEST_PROTOTYPE", from_user, from_role, to_role, rid)
    body = SubElement(root, "Body")
    SubElement(body, "MachineReference").text = machine_ref
    SubElement(body, "Description").text      = description
    SubElement(body, "Status").text           = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"PROTOTYPE_{rid[:8]}.xml")
    return rid, xml, path


def create_design_request(from_user: str, machine_ref: str,
                          specifications: str, request_id: str = None):
    """Manufacturer → Designer: request a machine design."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "REQUEST_DESIGN", from_user, "Manufacturer", "Designer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "MachineReference").text  = machine_ref
    SubElement(body, "Specifications").text    = specifications
    SubElement(body, "Status").text            = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"REQ_DESIGN_{rid[:8]}.xml")
    return rid, xml, path


def create_design_response(from_user: str, request_ref: str,
                           bom_items: list, cad_notes: str,
                           request_id: str = None):
    """
    Designer → Manufacturer: return a completed design with Bill of Materials.
    bom_items = [{"name": str, "quantity": str/int, "material": str}, ...]
    """
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "SEND_DESIGN", from_user, "Designer", "Manufacturer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "RequestReference").text = request_ref
    bom = SubElement(body, "BillOfMaterials")
    for item in bom_items:
        part = SubElement(bom, "Part")
        SubElement(part, "PartName").text     = str(item.get("name", ""))
        SubElement(part, "Quantity").text = str(item.get("quantity", 1))
        SubElement(part, "Material").text = str(item.get("material", ""))
    SubElement(body, "CADNotes").text = cad_notes
    SubElement(body, "Status").text   = "COMPLETED"
    xml  = _pretty(root)
    path = _save(xml, f"DESIGN_RESP_{rid[:8]}.xml")
    return rid, xml, path


def create_supply_request(from_user: str, machine_ref: str,
                          parts: list, request_id: str = None):
    """
    Manufacturer → Supplier: request machine components.
    parts = [{"name": str, "quantity": str/int}, ...]
    """
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "REQUEST_SUPPLY", from_user, "Manufacturer", "Supplier", rid)
    body = SubElement(root, "Body")
    SubElement(body, "MachineReference").text = machine_ref
    parts_el = SubElement(body, "RequestedParts")
    for p in parts:
        part = SubElement(parts_el, "Part")
        SubElement(part, "PartName").text     = str(p.get("name", ""))
        SubElement(part, "Quantity").text = str(p.get("quantity", 1))
    SubElement(body, "Status").text = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"REQ_SUPPLY_{rid[:8]}.xml")
    return rid, xml, path


def create_supply_response(from_user: str, request_ref: str,
                           parts_sent: list, request_id: str = None):
    """
    Supplier → Manufacturer: confirm dispatch of parts with invoice numbers.
    parts_sent = [{"name": str, "quantity": str/int}, ...]
    """
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "SEND_SUPPLY", from_user, "Supplier", "Manufacturer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "RequestReference").text = request_ref
    sent_el = SubElement(body, "PartsSent")
    for p in parts_sent:
        part = SubElement(sent_el, "Part")
        SubElement(part, "PartName").text          = str(p.get("name", ""))
        SubElement(part, "Quantity").text    = str(p.get("quantity", 1))
        SubElement(part, "InvoiceNumber").text = f"INV-{uuid.uuid4().hex[:6].upper()}"
    SubElement(body, "Status").text = "DISPATCHED"
    xml  = _pretty(root)
    path = _save(xml, f"SUPPLY_RESP_{rid[:8]}.xml")
    return rid, xml, path


def create_transportation_request(from_user: str, from_role: str,
                                  cargo: str, origin: str,
                                  destination: str, conditions: str,
                                  request_id: str = None):
    """Supplier or Manufacturer → Transporter: ship goods."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "REQUEST_TRANSPORTATION", from_user, from_role, "Transporter", rid)
    body = SubElement(root, "Body")
    SubElement(body, "CargoDescription").text    = cargo
    SubElement(body, "Origin").text              = origin
    SubElement(body, "Destination").text         = destination
    SubElement(body, "ShippingConditions").text  = conditions
    SubElement(body, "Status").text              = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"REQ_TRANSPORT_{rid[:8]}.xml")
    return rid, xml, path


def create_shipment_confirmation(from_user: str, request_ref: str,
                                 tracking_no: str, eta: str,
                                 request_id: str = None):
    """Transporter → All: confirm a shipment is en-route."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "CONFIRM_SHIPMENT", from_user, "Transporter", "All", rid)
    body = SubElement(root, "Body")
    SubElement(body, "RequestReference").text  = request_ref
    SubElement(body, "TrackingNumber").text    = tracking_no
    SubElement(body, "EstimatedArrival").text  = eta
    SubElement(body, "Status").text            = "IN_TRANSIT"
    xml  = _pretty(root)
    path = _save(xml, f"SHIPMENT_{rid[:8]}.xml")
    return rid, xml, path


def create_warehouse_receipt(from_user: str, cargo: str,
                             quantity: str, storage_location: str,
                             request_id: str = None):
    """Warehouse: record receipt of an incoming shipment."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "WAREHOUSE_RECEIPT", from_user, "Warehouse", "All", rid)
    body = SubElement(root, "Body")
    SubElement(body, "Cargo").text           = cargo
    SubElement(body, "Quantity").text        = str(quantity)
    SubElement(body, "StorageLocation").text = storage_location
    SubElement(body, "ReceiptNumber").text   = f"WH-{uuid.uuid4().hex[:6].upper()}"
    SubElement(body, "Status").text          = "STORED"
    xml  = _pretty(root)
    path = _save(xml, f"WH_RECEIPT_{rid[:8]}.xml")
    return rid, xml, path


def create_quote(from_user: str, machine_ref: str, estimated_price: str,
                 lead_time_days: str, notes: str = "",
                 request_id: str = None):
    """Manufacturer → Customer: send a price quote for a machine order."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "QUOTE", from_user, "Manufacturer", "Customer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "MachineReference").text = machine_ref
    SubElement(body, "EstimatedPrice").text   = estimated_price
    SubElement(body, "LeadTimeDays").text     = str(lead_time_days)
    SubElement(body, "Notes").text            = notes
    SubElement(body, "QuoteNumber").text      = f"QT-{uuid.uuid4().hex[:6].upper()}"
    SubElement(body, "Status").text           = "PENDING"
    xml  = _pretty(root)
    path = _save(xml, f"QUOTE_{rid[:8]}.xml")
    return rid, xml, path


def create_dispatch_to_customer(from_user: str, cargo: str, quantity: str,
                                customer_ref: str, notes: str = "",
                                request_id: str = None):
    """Warehouse → Customer: dispatch stored goods to the customer."""
    rid  = request_id or _new_id()
    root = Element("Transaction")
    _add_header(root, "DISPATCH_TO_CUSTOMER", from_user, "Warehouse", "Customer", rid)
    body = SubElement(root, "Body")
    SubElement(body, "Cargo").text            = cargo
    SubElement(body, "Quantity").text         = str(quantity)
    SubElement(body, "CustomerReference").text = customer_ref
    SubElement(body, "Notes").text            = notes
    SubElement(body, "DispatchNumber").text   = f"DISP-{uuid.uuid4().hex[:6].upper()}"
    SubElement(body, "Status").text           = "DISPATCHED"
    xml  = _pretty(root)
    path = _save(xml, f"DISPATCH_{rid[:8]}.xml")
    return rid, xml, path
