# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class RentalAccident(models.Model):
    _name = 'rental.accident'
    _description = 'Vehicle Accident Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'accident_date desc'

    name = fields.Char(string='Accident Reference', required=True, copy=False, readonly=True, default='New')
    
    # Related Records
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, tracking=True)
    contract_id = fields.Many2one('rental.contract', string='Rental Contract')
    customer_id = fields.Many2one('res.partner', string='Customer', related='contract_id.customer_id', store=True)
    
    # Accident Details
    accident_date = fields.Datetime(string='Accident Date/Time', required=True, tracking=True)
    location = fields.Char(string='Location', required=True)
    description = fields.Text(string='Accident Description', required=True)
    
    # Severity
    severity = fields.Selection([
        ('minor', 'Minor'),
        ('moderate', 'Moderate'),
        ('major', 'Major'),
        ('total_loss', 'Total Loss'),
    ], string='Severity', required=True, tracking=True)
    
    # Responsibility
    driver_at_fault = fields.Boolean(string='Driver at Fault', default=False)
    police_report = fields.Boolean(string='Police Report Filed', default=False)
    police_report_number = fields.Char(string='Police Report Number')
    
    # Insurance Claim
    insurance_claim_filed = fields.Boolean(string='Insurance Claim Filed', default=False)
    insurance_id = fields.Many2one('rental.insurance', string='Insurance Policy')
    claim_number = fields.Char(string='Claim Number')
    claim_amount = fields.Float(string='Claim Amount')
    claim_status = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('settled', 'Settled'),
    ], string='Claim Status')
    
    # Costs
    estimated_repair_cost = fields.Float(string='Estimated Repair Cost')
    actual_repair_cost = fields.Float(string='Actual Repair Cost')
    customer_liability = fields.Float(string='Customer Liability')
    
    # Repair
    repair_status = fields.Selection([
        ('pending', 'Pending Assessment'),
        ('in_repair', 'In Repair'),
        ('completed', 'Repair Completed'),
        ('written_off', 'Written Off'),
    ], string='Repair Status', default='pending', tracking=True)
    repair_completion_date = fields.Date(string='Repair Completion Date')
    
    # Documents
    document_ids = fields.Many2many('ir.attachment', string='Documents (Photos, Reports)')
    
    # Notes
    notes = fields.Text(string='Additional Notes')
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('rental.accident') or 'New'
        
        # Set vehicle status to accident
        if vals.get('vehicle_id'):
            vehicle = self.env['fleet.vehicle'].browse(vals['vehicle_id'])
            vehicle.rental_status = 'accident'
        
        return super(RentalAccident, self).create(vals)

    def action_file_insurance_claim(self):
        self.ensure_one()
        self.insurance_claim_filed = True
        self.claim_status = 'pending'

    def action_start_repair(self):
        for accident in self:
            accident.repair_status = 'in_repair'

    def action_complete_repair(self):
        for accident in self:
            accident.repair_status = 'completed'
            accident.repair_completion_date = fields.Date.today()
            # Return vehicle to available
            if accident.vehicle_id.rental_status == 'accident':
                accident.vehicle_id.rental_status = 'available'

    def action_write_off(self):
        for accident in self:
            accident.repair_status = 'written_off'
            accident.vehicle_id.rental_status = 'inactive'
