# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalVehicleCategory(models.Model):
    _name = 'rental.vehicle.category'
    _description = 'Vehicle Category for Rental'
    _order = 'sequence, name'

    name = fields.Char(string='Category Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    code = fields.Char(string='Code', required=True)
    description = fields.Text(string='Description', translate=True)
    
    # Pricing
    daily_rate = fields.Float(string='Daily Rate', required=True)
    weekly_rate = fields.Float(string='Weekly Rate', required=True)
    monthly_rate = fields.Float(string='Monthly Rate', required=True)
    
    # Discounts
    weekend_discount = fields.Float(string='Weekend Discount (%)', default=0.0)
    long_term_discount = fields.Float(string='Long Term Discount (>30 days) (%)', default=0.0)
    corporate_discount = fields.Float(string='Corporate Discount (%)', default=0.0)
    
    # Deposit
    deposit_amount = fields.Float(string='Security Deposit', required=True)
    
    # Image
    image = fields.Binary(string='Category Image')
    
    # Relations
    vehicle_ids = fields.One2many('fleet.vehicle', 'vehicle_category_id', string='Vehicles')
    pricing_ids = fields.One2many('rental.pricing', 'category_id', string='Seasonal Pricing')
    
    # Statistics
    vehicle_count = fields.Integer(string='Number of Vehicles', compute='_compute_vehicle_count')
    available_vehicles = fields.Integer(string='Available Vehicles', compute='_compute_available_vehicles')
    
    active = fields.Boolean(string='Active', default=True)

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Category code must be unique!'),
    ]

    @api.depends('vehicle_ids')
    def _compute_vehicle_count(self):
        for category in self:
            category.vehicle_count = len(category.vehicle_ids)

    @api.depends('vehicle_ids', 'vehicle_ids.rental_status')
    def _compute_available_vehicles(self):
        for category in self:
            category.available_vehicles = len(
                category.vehicle_ids.filtered(lambda v: v.rental_status == 'available')
            )

    @api.constrains('daily_rate', 'weekly_rate', 'monthly_rate', 'deposit_amount')
    def _check_positive_amounts(self):
        for category in self:
            if category.daily_rate <= 0 or category.weekly_rate <= 0 or category.monthly_rate <= 0 or category.deposit_amount < 0:
                raise ValidationError(_('Rates and deposit must be positive values!'))

    @api.constrains('weekend_discount', 'long_term_discount', 'corporate_discount')
    def _check_discount_range(self):
        for category in self:
            if not (0 <= category.weekend_discount <= 100) or \
               not (0 <= category.long_term_discount <= 100) or \
               not (0 <= category.corporate_discount <= 100):
                raise ValidationError(_('Discount percentages must be between 0 and 100!'))

    def get_price_for_duration(self, days, is_corporate=False):
        """Calculate price based on duration and customer type"""
        self.ensure_one()
        
        if days <= 0:
            return 0.0
        
        # Calculate base price
        if days >= 30:
            # Monthly rate
            months = days // 30
            remaining_days = days % 30
            base_price = (months * self.monthly_rate) + (remaining_days * self.daily_rate)
            
            # Apply long-term discount
            discount = self.long_term_discount / 100
            base_price = base_price * (1 - discount)
            
        elif days >= 7:
            # Weekly rate
            weeks = days // 7
            remaining_days = days % 7
            base_price = (weeks * self.weekly_rate) + (remaining_days * self.daily_rate)
        else:
            # Daily rate
            base_price = days * self.daily_rate
        
        # Apply corporate discount if applicable
        if is_corporate:
            discount = self.corporate_discount / 100
            base_price = base_price * (1 - discount)
        
        return base_price
