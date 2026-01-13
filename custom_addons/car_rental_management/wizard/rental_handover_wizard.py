# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalHandoverWizard(models.TransientModel):
    _name = 'rental.handover.wizard'
    _description = 'Vehicle Handover Wizard'

    contract_id = fields.Many2one('rental.contract', string='Contract', required=True, readonly=True)
    vehicle_id = fields.Many2one('fleet.vehicle', related='contract_id.vehicle_id', readonly=True)
    customer_id = fields.Many2one('res.partner', related='contract_id.customer_id', readonly=True)
    
    # Handover Details
    handover_date = fields.Datetime(string='Handover Date/Time', required=True, default=fields.Datetime.now)
    initial_mileage = fields.Float(string='Current Mileage', required=True)
    fuel_level = fields.Selection([
        ('empty', 'Empty'),
        ('quarter', '1/4 Tank'),
        ('half', '1/2 Tank'),
        ('three_quarter', '3/4 Tank'),
        ('full', 'Full Tank'),
    ], string='Fuel Level', required=True, default='full')
    
    # Vehicle Condition
    condition_notes = fields.Text(string='Vehicle Condition Notes', required=True)
    has_scratches = fields.Boolean(string='Has Scratches/Dents')
    has_damages = fields.Boolean(string='Has Damages')
    damage_description = fields.Text(string='Damage Description')
    
    # Documents Check
    vehicle_documents_ok = fields.Boolean(string='Vehicle Documents OK', default=True)
    insurance_documents_ok = fields.Boolean(string='Insurance Documents OK', default=True)
    
    # Photos
    photo_front = fields.Binary(string='Front Photo')
    photo_back = fields.Binary(string='Back Photo')
    photo_left = fields.Binary(string='Left Side Photo')
    photo_right = fields.Binary(string='Right Side Photo')
    photo_interior = fields.Binary(string='Interior Photo')
    photo_dashboard = fields.Binary(string='Dashboard Photo')

    @api.constrains('initial_mileage')
    def _check_mileage(self):
        for wizard in self:
            if wizard.initial_mileage < 0:
                raise ValidationError(_('Mileage cannot be negative!'))
            if wizard.vehicle_id.current_mileage and wizard.initial_mileage < wizard.vehicle_id.current_mileage:
                raise ValidationError(_('Initial mileage cannot be less than current vehicle mileage!'))

    def action_confirm_handover(self):
        self.ensure_one()
        
        # Prepare condition notes
        condition_notes = self.condition_notes
        if self.has_scratches or self.has_damages:
            condition_notes += "\n\n"
            if self.has_scratches:
                condition_notes += _("Scratches/Dents: Yes\n")
            if self.has_damages:
                condition_notes += _("Damages: %s\n") % self.damage_description
        
        # Complete handover in contract
        self.contract_id.action_complete_handover(
            initial_mileage=self.initial_mileage,
            fuel_level=self.fuel_level,
            condition_notes=condition_notes
        )
        
        # Attach photos to contract
        if self.photo_front:
            self.env['ir.attachment'].create({
                'name': 'Front Photo - Handover',
                'datas': self.photo_front,
                'res_model': 'rental.contract',
                'res_id': self.contract_id.id,
            })
        
        return {'type': 'ir.actions.act_window_close'}
