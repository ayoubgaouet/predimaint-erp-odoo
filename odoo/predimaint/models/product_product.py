# -*- coding: utf-8 -*-
from odoo import api, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _predimaint_set_initial_stock(self, quantities):
        """Stock de départ des pièces détachées (données de démonstration, séance S11).

        ``quantities`` : {identifiant XML du produit: quantité}. Une pièce qui a déjà du
        stock n'est pas modifiée : relancer la mise à jour du module ne double jamais le
        stock et n'écrase pas un inventaire fait dans l'interface.
        Passe par un ajustement d'inventaire standard (stock.quant), comme le ferait le
        magasinier dans Inventaire > Opérations > Ajustements physiques.
        """
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        if not warehouse:
            return False
        Quant = self.env['stock.quant'].with_context(inventory_mode=True)
        for xmlid, qty in quantities.items():
            product = self.env.ref(xmlid, raise_if_not_found=False)
            if not product or product.qty_available or qty <= 0:
                continue
            Quant.create({
                'product_id': product.id,
                'location_id': warehouse.lot_stock_id.id,
                'inventory_quantity': qty,
            }).action_apply_inventory()
        return True
