# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResPartnerVendor(models.Model):
    _inherit = 'res.partner'

    # Vendor Flag
    is_vendor = fields.Boolean(
        string='Is a Vendor',
        help='Check if this contact is a vehicle vendor/supplier'
    )

    # Vendor Statistics
    total_orders = fields.Integer(
        string='Total Orders',
        compute='_compute_vendor_stats',
        store=True
    )
    total_vehicles_supplied = fields.Integer(
        string='Total Vehicles Supplied',
        compute='_compute_vendor_stats',
        store=True
    )
    total_purchase_amount = fields.Float(
        string='Total Purchase Amount',
        compute='_compute_vendor_stats',
        store=True
    )

    # Vendor Orders
    vendor_order_ids = fields.One2many(
        'vendor.order',
        'vendor_id',
        string='Vendor Orders'
    )

    @api.depends('vendor_order_ids', 'vendor_order_ids.state', 'vendor_order_ids.purchase_price')
    def _compute_vendor_stats(self):
        for partner in self:
            if partner.is_vendor:
                orders = partner.vendor_order_ids
                partner.total_orders = len(orders)
                partner.total_vehicles_supplied = len(orders.filtered(lambda o: o.state == 'fleet_added'))
                partner.total_purchase_amount = sum(orders.mapped('purchase_price'))
            else:
                partner.total_orders = 0
                partner.total_vehicles_supplied = 0
                partner.total_purchase_amount = 0