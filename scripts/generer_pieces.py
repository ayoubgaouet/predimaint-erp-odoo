# Génère odoo/predimaint/data/predimaint_pieces_data.xml (séance S11).
import sys, io
from xml.sax.saxutils import escape

FOURN = [
    # id, nom, ville, délai (jours)
    ('fournisseur_transmission', 'Roulements et Transmission Cap Bon', 'Nabeul', 3),
    ('fournisseur_hydraulique', 'Hydraulique du Sahel', 'Sousse', 5),
    ('fournisseur_air', 'Air Comprimé Méditerranée', 'Tunis', 4),
    ('fournisseur_electrique', 'Électro Industrie Nabeul', 'Nabeul', 2),
    ('fournisseur_pompes', 'Pompes et Fluides Bizerte', 'Bizerte', 7),
]
# code, désignation, usage, prix, fournisseur, min, max, stock initial
PIECES = [
    ('PD-ROUL-6205', 'Roulement à billes 6205-2RS', 'Moteurs, pompes, convoyeurs', 18.5, 'transmission', 4, 12, 8),
    ('PD-ROUL-6308', 'Roulement à billes 6308-2RS', 'Presses, compresseurs', 42, 'transmission', 2, 6, 3),
    ('PD-ROUL-22212', 'Roulement à rotule 22212', 'Presses', 165, 'transmission', 1, 3, 2),
    ('PD-COUR-SPA1250', 'Courroie trapézoïdale SPA 1250', 'Compresseurs, convoyeurs', 24, 'transmission', 4, 10, 6),
    ('PD-COUR-HTD8M', 'Courroie crantée HTD 8M-1200', 'Convoyeurs', 58, 'transmission', 2, 5, 2),
    ('PD-ACCO-ELAST', 'Accouplement élastique', 'Pompes, compresseurs', 95, 'transmission', 1, 3, 1),
    ('PD-BAND-CONV', 'Bande transporteuse (mètre)', 'Convoyeurs', 70, 'transmission', 10, 30, 15),
    ('PD-ROUL-CONV', 'Rouleau porteur de convoyeur', 'Convoyeurs', 35, 'transmission', 4, 12, 6),
    ('PD-JOIN-VERIN', 'Kit de joints de vérin', 'Presses', 120, 'hydraulique', 2, 5, 3),
    ('PD-FLEX-HP', 'Flexible hydraulique haute pression 1/2"', 'Presses', 65, 'hydraulique', 2, 6, 4),
    ('PD-FILT-HYD', 'Filtre hydraulique de retour', 'Presses', 38, 'hydraulique', 3, 8, 5),
    ('PD-HUIL-HLP46', 'Huile hydraulique HLP 46 (bidon 20 L)', 'Presses', 110, 'hydraulique', 2, 6, 4),
    ('PD-CLAP-SECU', 'Clapet de sécurité hydraulique', 'Presses', 210, 'hydraulique', 1, 2, 1),
    ('PD-CAPT-PRES', 'Capteur de pression 0-250 bar', 'Presses, pompes', 185, 'hydraulique', 1, 3, 2),
    ('PD-FILT-AIR', 'Filtre à air de compresseur', 'Compresseurs', 45, 'air', 3, 8, 6),
    ('PD-FILT-HUILE', 'Filtre à huile de compresseur', 'Compresseurs', 32, 'air', 3, 8, 5),
    ('PD-SEPA-HUILE', 'Séparateur air/huile', 'Compresseurs', 140, 'air', 1, 4, 2),
    ('PD-HUIL-COMP', 'Huile de compresseur synthétique (5 L)', 'Compresseurs', 85, 'air', 2, 5, 3),
    ('PD-SOUP-SECU', 'Soupape de sécurité 10 bar', 'Compresseurs', 75, 'air', 1, 3, 2),
    ('PD-PURG-AUTO', 'Purgeur automatique de condensats', 'Compresseurs', 60, 'air', 1, 3, 1),
    ('PD-MOTE-2K2', 'Moteur électrique 2,2 kW', 'Convoyeurs, pompes', 690, 'electrique', 1, 2, 1),
    ('PD-CONT-25A', 'Contacteur 25 A', 'Toutes machines', 55, 'electrique', 2, 6, 4),
    ('PD-RELA-THER', 'Relais thermique 9-13 A', 'Toutes machines', 48, 'electrique', 2, 5, 3),
    ('PD-VARI-2K2', 'Variateur de fréquence 2,2 kW', 'Convoyeurs, pompes', 850, 'electrique', 1, 2, 1),
    ('PD-CAPT-INDU', 'Détecteur inductif M18', 'Convoyeurs', 39, 'electrique', 2, 6, 3),
    ('PD-CAPT-TEMP', 'Sonde de température PT100', 'Toutes machines', 52, 'electrique', 2, 5, 3),
    ('PD-CAPT-VIB', 'Capteur de vibration piézoélectrique', 'Toutes machines', 240, 'electrique', 1, 3, 1),
    ('PD-GARN-MECA', 'Garniture mécanique de pompe', 'Pompes', 130, 'pompes', 1, 4, 2),
    ('PD-TURB-POMP', 'Turbine de pompe centrifuge', 'Pompes', 320, 'pompes', 1, 2, 1),
    ('PD-JOIN-TORI', 'Lot de joints toriques', 'Pompes, compresseurs', 22, 'pompes', 3, 10, 6),
]
assert len(PIECES) == 30

def xid(code):
    return 'piece_' + code[3:].lower().replace('-', '_')

o = []
o.append('<?xml version="1.0" encoding="utf-8"?>')
o.append('<!-- Séance S11 : achats et pièces détachées. Fichier généré ; fournisseurs fictifs. -->')
o.append('<odoo>')
o.append('    <data noupdate="1">')
o.append('        <!-- Catégorie de produits -->')
o.append('        <record id="product_category_pieces" model="product.category">')
o.append('            <field name="name">Pièces détachées maintenance</field>')
o.append('            <field name="parent_id" ref="product.product_category_all"/>')
o.append('        </record>')
o.append('')
o.append('        <!-- Fournisseurs (fictifs) -->')
for i, nom, ville, _d in FOURN:
    o.append(f'        <record id="{i}" model="res.partner">')
    o.append(f'            <field name="name">{escape(nom)}</field>')
    o.append('            <field name="is_company" eval="True"/>')
    o.append('            <field name="supplier_rank" eval="1"/>')
    o.append(f'            <field name="city">{escape(ville)}</field>')
    o.append('            <field name="country_id" ref="base.tn"/>')
    o.append('        </record>')
o.append('')
o.append('        <!-- 30 pièces détachées : stockables, achetables, route « Acheter », fournisseur principal -->')
delais = {i.split('_', 1)[1]: d for i, _n, _v, d in FOURN}
for code, nom, usage, prix, f, mn, mx, _q in PIECES:
    x = xid(code)
    o.append(f'        <record id="{x}" model="product.product">')
    o.append(f'            <field name="name">{escape(nom)}</field>')
    o.append(f'            <field name="default_code">{code}</field>')
    o.append('            <field name="detailed_type">product</field>')
    o.append('            <field name="categ_id" ref="product_category_pieces"/>')
    o.append('            <field name="sale_ok" eval="False"/>')
    o.append('            <field name="purchase_ok" eval="True"/>')
    o.append(f'            <field name="standard_price" eval="{prix}"/>')
    o.append(f'            <field name="description_purchase">Usage : {escape(usage)}</field>')
    o.append("            <field name=\"route_ids\" eval=\"[(4, ref('purchase_stock.route_warehouse0_buy'))]\"/>")
    o.append(f"            <field name=\"seller_ids\" eval=\"[(0, 0, {{'partner_id': ref('fournisseur_{f}'), 'price': {prix}, 'min_qty': 1, 'delay': {delais[f]}}})]\"/>")
    o.append('        </record>')
o.append('')
o.append('        <!-- Stock minimum et maximum : sous le minimum, Odoo propose un achat jusqu\'au maximum -->')
for code, nom, usage, prix, f, mn, mx, _q in PIECES:
    x = xid(code)
    o.append(f'        <record id="regle_{x}" model="stock.warehouse.orderpoint">')
    o.append(f'            <field name="product_id" ref="{x}"/>')
    o.append(f'            <field name="product_min_qty" eval="{mn}"/>')
    o.append(f'            <field name="product_max_qty" eval="{mx}"/>')
    o.append('        </record>')
o.append('    </data>')
o.append('')
o.append('    <!-- Stock de départ : rejoué à chaque mise à jour, mais sans effet sur une pièce qui a déjà du stock -->')
o.append('    <data>')
o.append('        <function model="product.product" name="_predimaint_set_initial_stock">')
qs = ', '.join(f"'predimaint.{xid(c)}': {q}" for c, *_r, q in PIECES)
o.append(f'            <value eval="{{{qs}}}"/>')
o.append('        </function>')
o.append('    </data>')
o.append('</odoo>')
io.open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(o) + '\n')
print('ok', len(PIECES), 'pièces')
