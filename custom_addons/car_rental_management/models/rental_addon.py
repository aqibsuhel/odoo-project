# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class RentalAddon(models.Model):
    _name = 'rental.addon'
    _description = 'Rental Add-on Services'
    _order = 'sequence, name'

    name = fields.Char(string='Add-on Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    code = fields.Char(string='Code', required=True)
    description = fields.Text(string='Description', translate=True)
    
    # Pricing
    price = fields.Float(string='Daily Price', required=True)
    
    # Type
    addon_type = fields.Selection([
        ('gps', 'GPS Navigation'),
        ('child_seat', 'Child Seat'),
        ('wifi', 'WiFi Hotspot'),
        ('insurance_upgrade', 'Insurance Upgrade'),
        ('additional_driver', 'Additional Driver'),
        ('roadside_assistance', 'Roadside Assistance'),
        ('other', 'Other'),
    ], string='Type', required=True, default='other')
    
    # Availability
    quantity_available = fields.Integer(string='Quantity Available')
    currently_in_use = fields.Integer(string='Currently in Use', compute='_compute_in_use')
    
    # Image
    image = fields.Binary(string='Image')
    
    # Active
    active = fields.Boolean(string='Active', default=True)
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Add-on code must be unique!'),
    ]

    def _compute_in_use(self):
        for addon in self:
            # Count active bookings and contracts using this addon
            active_bookings = self.env['rental.booking'].search_count([
                ('addon_ids', 'in', addon.id),
                ('state', 'in', ['confirmed', 'ongoing']),
            ])
            active_contracts = self.env['rental.contract'].search_count([
                ('addon_ids', 'in', addon.id),
                ('state', 'in', ['confirmed', 'ongoing']),
            ])
            addon.currently_in_use = active_bookings + active_contracts
