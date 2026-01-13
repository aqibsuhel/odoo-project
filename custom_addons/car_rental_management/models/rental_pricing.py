# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalPricing(models.Model):
    _name = 'rental.pricing'
    _description = 'Rental Pricing & Tariff'
    _order = 'start_date desc'

    name = fields.Char(string='Pricing Rule Name', required=True)
    category_id = fields.Many2one('rental.vehicle.category', string='Vehicle Category', required=True)
    
    # Period
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    
    # Pricing Type
    pricing_type = fields.Selection([
        ('seasonal', 'Seasonal'),
        ('promotional', 'Promotional'),
        ('weekend', 'Weekend'),
        ('special', 'Special Event'),
    ], string='Pricing Type', required=True, default='seasonal')
    
    # Rates
    daily_rate = fields.Float(string='Daily Rate')
    weekly_rate = fields.Float(string='Weekly Rate')
    monthly_rate = fields.Float(string='Monthly Rate')
    
    # Or Discount
    use_discount = fields.Boolean(string='Use Discount Instead', default=False)
    discount_percentage = fields.Float(string='Discount (%)')
    
    # Active
    active = fields.Boolean(string='Active', default=True)
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for pricing in self:
            if pricing.end_date <= pricing.start_date:
                raise ValidationError(_('End date must be after start date!'))

    @api.constrains('discount_percentage')
    def _check_discount(self):
        for pricing in self:
            if pricing.use_discount and not (0 <= pricing.discount_percentage <= 100):
                raise ValidationError(_('Discount percentage must be between 0 and 100!'))
