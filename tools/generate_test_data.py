"""Genere le jeu de factures fictives de test du robot UiPath.

Usage : python gen.py <dossier_sortie>
Cree <dossier_sortie>/Factures_Entrantes/*.pdf, Referentiel_Fournisseurs.xlsx
et Resultats_Attendus.xlsx. Toutes les donnees sont fictives.
"""
import os
import subprocess
import sys

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = sys.argv[1]
INV = os.path.join(OUT, "Factures_Entrantes")
os.makedirs(INV, exist_ok=True)
W, H = A4

FOURN = [
    ("F001", "Atlas Fournitures SARL", "compta@atlas-fournitures.test"),
    ("F002", "Medina Tech", "factures@medinatech.test"),
    ("F003", "Sahel Logistique", "billing@sahel-logistique.test"),
    ("F004", "Carthage Office", "contact@carthage-office.test"),
    ("F005", "Kairouan Print", "admin@kairouan-print.test"),
]

# (fichier, fournisseur, n facture, date, PO, lignes[(desc, qte, pu)], layout, ttc_force, scannee)
CASES = [
    ("facture_01.pdf", "Atlas Fournitures SARL", "FAC-2026-0101", "02/10/2026", "PO-4521",
     [("Ramettes papier A4", 40, 4.50), ("Stylos (boite de 50)", 6, 12.00)], "A", None, False),
    ("facture_02.pdf", "Medina Tech", "FAC-2026-0102", "05/10/2026", "PO-4530",
     [("Ecran 27 pouces", 3, 219.00), ("Clavier sans fil", 3, 39.90)], "A", None, False),
    ("facture_03.pdf", "Sahel Logistique", "SL-88412", "07/10/2026", "PO-4533",
     [("Transport palettes Tunis-Sousse", 2, 180.00)], "B", None, False),
    ("facture_04.pdf", "Kairouan Print", "FAC-2026-0104", "09/10/2026", None,
     [("Impression flyers A5 (x2000)", 1, 260.00)], "A", None, False),
    ("facture_05.pdf", "Medina Tech", "FAC-2026-0105", "12/10/2026", "PO-4547",
     [("Serveur rack 2U", 2, 4350.00), ("Licence hyperviseur", 2, 890.00)], "A", None, False),
    ("facture_06.pdf", "Nova Distribution", "ND-2026-077", "14/10/2026", "PO-4551",
     [("Fournitures diverses", 1, 540.00)], "B", None, False),
    ("facture_07.pdf", "Atlas Fournitures SARL", "FAC-2026-0107", "16/10/2026", "PO-4560",
     [("Classeurs", 50, 3.20), ("Agrafeuses", 10, 8.50)], "A", 300.00, False),
    ("facture_08.pdf", "Carthage Office", "CO-2026-1203", "19/10/2026", "PO-4566",
     [("Fauteuil de bureau", 4, 129.00)], "A", None, True),
]


def eur(x):
    return f"{x:,.2f}".replace(",", " ").replace(".", ",") + " EUR"


def draw(c, f, num, date, po, lines, layout, ttc_override):
    ht = round(sum(q * p for _, q, p in lines), 2)
    tva = round(ht * 0.20, 2)
    ttc = ttc_override if ttc_override is not None else round(ht + tva, 2)
    if layout == "A":
        c.setFillColor(colors.HexColor("#1f3864"))
        c.rect(0, H - 90, W, 90, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(40, H - 50, f)
        c.setFont("Helvetica", 10)
        c.drawString(40, H - 70, "Fournisseur - Adresse fictive, Tunisie")
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 24)
        c.drawRightString(W - 40, H - 130, "FACTURE")
        c.setFont("Helvetica", 11)
        y = H - 170
        for k, v in [("Facture N° :", num), ("Date :", date), ("N° Commande :", po or "")]:
            if k.startswith("N° Commande") and not po:
                continue
            c.drawString(W - 260, y, k)
            c.drawString(W - 150, y, v)
            y -= 18
        c.drawString(40, H - 170, "Client : Societe Demo Client")
        c.drawString(40, H - 188, "12 rue de l'Exemple, 75000 Paris")
    else:
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, H - 60, f.upper())
        c.setFont("Helvetica", 10)
        c.drawString(40, H - 76, "Adresse fictive - Zone industrielle")
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, H - 120, f"Invoice / Facture : {num}")
        c.setFont("Helvetica", 11)
        c.drawString(40, H - 140, f"Date de facturation : {date}")
        if po:
            c.drawString(40, H - 158, f"Reference commande : {po}")
        c.drawString(330, H - 120, "Facture a : Societe Demo Client")
    y = H - 240
    c.setFillColor(colors.HexColor("#e8ecf4"))
    c.rect(40, y - 6, W - 80, 22, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 10)
    for x, t in [(48, "Description"), (330, "Qte"), (390, "Prix unitaire"), (490, "Total")]:
        c.drawString(x, y, t)
    c.setFont("Helvetica", 10)
    y -= 24
    for d, q, p in lines:
        c.drawString(48, y, d)
        c.drawString(330, y, str(q))
        c.drawString(390, y, eur(p))
        c.drawString(490, y, eur(q * p))
        y -= 18
    y -= 20
    c.line(330, y + 12, W - 40, y + 12)
    for k, v, b in [("Total HT", ht, False), ("TVA 20%", tva, False), ("Total TTC", ttc, True)]:
        c.setFont("Helvetica-Bold" if b else "Helvetica", 12 if b else 11)
        c.drawString(330, y, k + " :")
        c.drawRightString(W - 40, y, eur(v))
        y -= 20
    c.setFont("Helvetica", 9)
    c.drawString(40, 80, "Paiement a 30 jours. Penalites de retard : 3 fois le taux d'interet legal.")
    c.setFillColor(colors.red)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(W / 2, 40, "DOCUMENT FICTIF - DONNEES DE TEST POUR UN PROJET D'APPRENTISSAGE RPA")
    return ht, tva, ttc


expected = []
for fn, f, num, date, po, lines, layout, ov, scanned in CASES:
    path = os.path.join(INV, fn)
    tmp = path + ".tmp.pdf" if scanned else path
    c = canvas.Canvas(tmp, pagesize=A4)
    c.setTitle(f"Facture {num}")
    ht, tva, ttc = draw(c, f, num, date, po, lines, layout, ov)
    c.save()
    if scanned:
        from PIL import Image, ImageFilter
        base = path + ".tmp"
        subprocess.run(["pdftoppm", "-r", "110", "-gray", "-png", "-singlefile", tmp, base], check=True)
        im = Image.open(base + ".png").convert("L").rotate(1.2, expand=True, fillcolor=255)
        im = im.filter(ImageFilter.GaussianBlur(0.6))
        im.save(path, "PDF", resolution=110)
        os.remove(base + ".png")
        os.remove(tmp)
    known = any(n == f for _, n, _ in FOURN)
    if not known:
        st = "EXCEPTION - fournisseur inconnu"
    elif not po:
        st = "EXCEPTION - numero de commande manquant"
    elif abs(ht + tva - ttc) > 0.01:
        st = "EXCEPTION - total TTC incoherent"
    elif ttc > 10000:
        st = "VALIDATION HUMAINE - montant > 10 000 EUR"
    else:
        st = "OK - traitee automatiquement"
    expected.append((fn, f, num, date, po or "", ht, tva, ttc, "oui (OCR)" if scanned else "non", st))

hdr_font = Font(bold=True, color="FFFFFF")
hdr_fill = PatternFill("solid", fgColor="1F3864")

wb = Workbook()
ws = wb.active
ws.title = "Fournisseurs"
ws.append(["Code", "Nom", "Email", "Actif"])
for code, n, e in FOURN:
    ws.append([code, n, e, "Oui"])
for cell in ws[1]:
    cell.font, cell.fill = hdr_font, hdr_fill
for col, w in zip("ABCD", [8, 28, 34, 8]):
    ws.column_dimensions[col].width = w
wb.save(os.path.join(OUT, "Referentiel_Fournisseurs.xlsx"))

wb = Workbook()
ws = wb.active
ws.title = "Resultats attendus"
ws.append(["Fichier", "Fournisseur", "N° Facture", "Date", "N° Commande", "Total HT", "TVA",
           "Total TTC", "Scannee", "Statut attendu"])
for r in expected:
    ws.append(list(r))
for cell in ws[1]:
    cell.font, cell.fill = hdr_font, hdr_fill
for col, w in zip("ABCDEFGHIJ", [14, 24, 16, 12, 13, 11, 10, 11, 10, 42]):
    ws.column_dimensions[col].width = w
wb.save(os.path.join(OUT, "Resultats_Attendus.xlsx"))
for r in expected:
    print(r)
