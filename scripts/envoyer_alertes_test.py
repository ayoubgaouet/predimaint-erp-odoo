# -*- coding: utf-8 -*-
"""Envoie un lot d'alertes de TEST à Odoo par XML-RPC (séance S12).

Ces alertes sont simulées : elles servent à remplir les vues d'analyse
(graphique et tableau croisé) en attendant le vrai connecteur Big Data.
Elles passent par la même méthode create_from_api que le connecteur.

Usage (PowerShell) :
    & "C:\\Program Files\\Odoo 17.0.20260930\\python\\python.exe" "scripts\\envoyer_alertes_test.py"

Connexion : variables ODOO_URL, ODOO_DB, ODOO_USER, ODOO_KEY (mot de passe demandé
au clavier s'il est absent). Aucun mot de passe n'est écrit dans ce fichier.
"""
import getpass
import os
import sys
import xmlrpc.client

# machine, grandeur, valeur, date (UTC). Valeurs au-dessus du seuil d'alerte
# (surveillance) ou du seuil critique de la catégorie.
ALERTES = [
    ('COMP-04', 'temperature', 96.0, '2026-10-08 09:15:00'),
    ('COMP-04', 'vibration', 5.2, '2026-10-21 14:40:00'),
    ('PRESSE-03', 'pression', 186.0, '2026-10-27 10:05:00'),
    ('POMPE-05', 'vibration', 3.1, '2026-11-03 08:30:00'),
    ('COMP-04', 'temperature', 99.5, '2026-11-10 16:20:00'),
    ('CONV-04', 'vibration', 3.4, '2026-11-12 11:00:00'),
    ('PRESSE-03', 'temperature', 66.0, '2026-11-18 13:45:00'),
    ('POMPE-05', 'pression', 6.4, '2026-11-24 07:50:00'),
    ('CONV-04', 'temperature', 74.0, '2026-11-29 15:10:00'),
    ('COMP-04', 'vibration', 7.6, '2026-12-02 09:00:00'),
    ('PRESSE-03', 'vibration', 4.9, '2026-12-04 10:30:00'),
    ('POMPE-05', 'temperature', 69.0, '2026-12-07 12:15:00'),
    ('CONV-04', 'vibration', 4.8, '2026-12-09 08:20:00'),
    ('PRESSE-01', 'bruit_db', 87.0, '2026-12-10 17:05:00'),
]


def main():
    url = os.environ.get('ODOO_URL', 'http://localhost:8070')
    db = os.environ.get('ODOO_DB', 'predimaint')
    user = os.environ.get('ODOO_USER', 'admin')
    key = os.environ.get('ODOO_KEY') or getpass.getpass(f"Mot de passe ou clé d'API de {user} : ")

    uid = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common').authenticate(db, user, key, {})
    if not uid:
        sys.exit("Authentification refusée.")
    models = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/object')
    for sensor, measure, value, date in ALERTES:
        r = models.execute_kw(db, uid, key, 'predimaint.alert', 'create_from_api', [{
            'sensor_ref': sensor, 'measure_type': measure, 'value': value, 'alert_date': date}])
        print(f"{r.get('alert_name')}  {sensor:10} {measure:12} {value:7}  "
              f"{r.get('severity')}  demande : {r.get('request_id') or '-'}")


if __name__ == '__main__':
    main()
