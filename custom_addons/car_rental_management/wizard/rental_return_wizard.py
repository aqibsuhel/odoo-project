# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalReturnWizard(models.TransientModel):
    _name = 'rental.return.wizard'
    _description = 'Vehicle Return Wizard'

    contract_id = fields.Many2one('rental.contract', string='Contract', required=True, readonly=True)
    vehicle_id = fields.Many2one('fleet.vehicle', related='contract_id.vehicle_id', readonly=True)
    customer_id = fields.Many2one('res.partner', related='contract_id.customer_id', readonly=True)
    
    initial_mileage = fields.Float(string='Initial Mileage', related='contract_id.initial_mileage', readonly=True)
    
    # Return Details
    return_date = fields.Datetime(string='Return Date/Time', required=True, default=fields.Datetime.now)
    return_mileage = fields.Float(string='Return Mileage', required=True)
    mileage_driven = fields.Float(string='Mileage Driven', compute='_compute_mileage_driven')
    
    fuel_level = fields.Selection([
        ('empty', 'Empty'),
        ('quarter', '1/4 Tank'),
        ('half', '1/2 Tank'),
        ('three_quarter', '3/4 Tank'),
        ('full', 'Full Tank'),
    ], string='Fuel Level', required=True)
    
    # Vehicle Condition
    condition_notes = fields.Text(string='Return Condition Notes', required=True)
    has_damages = fields.Boolean(string='New Damages Found')
    damage_description = fields.Text(string='Damage Description')
    
    # Charges
    damage_fee = fields.Float(string='Damage Charges')
    fuel_fee = fields.Float(string='Fuel Charges')
    cleaning_fee = fields.Float(string='Cleaning Charges')
    other_charges = fields.Float(string='Other Charges')
    total_extra_charges = fields.Float(string='Total Extra Charges', compute='_compute_total_charges')
    
    # Late Return
    is_late = fields.Boolean(string='Late Return', compute='_compute_late_return')
    late_hours = fields.Float(string='Hours Late', compute='_compute_late_return')
    late_fee = fields.Float(string='Late Fee', compute='_compute_late_fee')
    
    # Photos
    photo_front = fields.Binary(string='Front Photo')
    photo_back = fields.Binary(string='Back Photo')
    photo_left = fields.Binary(string='Left Side Photo')
    photo_right = fields.Binary(string='Right Side Photo')
    photo_interior = fields.Binary(string='Interior Photo')
    photo_dashboard = fields.Binary(string='Dashboard Photo')
    
    # Customer Acceptance
    customer_accepts = fields.Boolean(string='Customer Accepts Charges', default=False)

    @api.depends('initial_mileage', 'return_mileage')
    def _compute_mileage_driven(self):
        for wizard in self:
            wizard.mileage_driven = wizard.return_mileage - wizard.initial_mileage if wizard.return_mileage > wizard.initial_mileage else 0

    @api.depends('return_date')
    def _compute_late_return(self):
        for wizard in self:
            if wizard.return_date and wizard.contract_id.end_date:
                if wizard.return_date > wizard.contract_id.end_date:
                    wizard.is_late = True
                    delta = wizard.return_date - wizard.contract_id.end_date
                    wizard.late_hours = delta.total_seconds() / 3600
                else:
                    wizard.is_late = False
                    wizard.late_hours = 0
            else:
                wizard.is_late = False
                wizard.late_hours = 0

    @api.depends('is_late', 'late_hours')
    def _compute_late_fee(self):
        for wizard in self:
            if wizard.is_late and wizard.late_hours > 0:
                # Calculate daily rate and convert to hourly
                daily_rate = wizard.contract_id.base_rental_amount / wizard.contract_id.duration_days
                hourly_rate = daily_rate / 24
                # Apply 150% penalty
                wizard.late_fee = wizard.late_hours * hourly_rate * 1.5
            else:
                wizard.late_fee = 0

    @api.depends('damage_fee', 'fuel_fee', 'cleaning_fee', 'other_charges', 'late_fee')
    def _compute_total_charges(self):
        for wizard in self:
            wizard.total_extra_charges = (
                wizard.damage_fee +
                wizard.fuel_fee +
                wizard.cleaning_fee +
                wizard.other_charges +
                wizard.late_fee
            )

    @api.constrains('return_mileage', 'initial_mileage')
    def _check_mileage(self):
        for wizard in self:
            if wizard.return_mileage < 0:
                raise ValidationError(_('Mileage cannot be negative!'))
            if wizard.return_mileage < wizard.initial_mileage:
                raise ValidationError(_('Return mileage cannot be less than initial mileage!'))

    def action_confirm_return(self):
        self.ensure_one()
        
        # Check if customer accepts charges
        if self.total_extra_charges > 0 and not self.customer_accepts:
            raise ValidationError(_('Customer must accept the extra charges before completing the return!'))
        
        # Prepare condition notes
        condition_notes = self.condition_notes
        if self.has_damages:
            condition_notes += "\n\n" + _("New Damages: %s") % self.damage_description
        
        # Complete return in contract
        self.contract_id.action_complete_return(
            return_mileage=self.return_mileage,
            fuel_level=self.fuel_level,
            condition_notes=condition_notes,
            damage_fee=self.damage_fee,
            fuel_fee=self.fuel_fee,
            other_charges=self.cleaning_fee + self.other_charges
        )
        
        # Attach photos to contract
        if self.photo_front:
            self.env['ir.attachment'].create({
                'name': 'Front Photo - Return',
                'datas': self.photo_front,
                'res_model': 'rental.contract',
                'res_id': self.contract_id.id,
            })
        
        # Open the invoice
        return self.contract_id.action_view_invoice()
