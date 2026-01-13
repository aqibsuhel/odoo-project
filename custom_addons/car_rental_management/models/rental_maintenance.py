# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalMaintenance(models.Model):
    _name = 'rental.maintenance'
    _description = 'Vehicle Maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'scheduled_date desc'

    name = fields.Char(string='Maintenance Reference', required=True, copy=False, readonly=True, default='New')
    
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, tracking=True)
    
    # Type
    maintenance_type = fields.Selection([
        ('routine', 'Routine Service'),
        ('repair', 'Repair'),
        ('inspection', 'Inspection'),
        ('oil_change', 'Oil Change'),
        ('tire', 'Tire Service'),
        ('brake', 'Brake Service'),
        ('other', 'Other'),
    ], string='Type', required=True)
    
    # Dates
    scheduled_date = fields.Date(string='Scheduled Date', required=True, tracking=True)
    start_date = fields.Date(string='Start Date', tracking=True)
    completion_date = fields.Date(string='Completion Date', tracking=True)
    
    # Mileage
    current_mileage = fields.Float(string='Current Mileage', related='vehicle_id.current_mileage')
    next_service_mileage = fields.Float(string='Next Service at Mileage')
    
    # Workshop
    workshop_name = fields.Char(string='Workshop/Vendor Name')
    workshop_contact = fields.Char(string='Workshop Contact')
    
    # Cost
    estimated_cost = fields.Float(string='Estimated Cost')
    actual_cost = fields.Float(string='Actual Cost')
    
    # Details
    description = fields.Text(string='Description', required=True)
    work_done = fields.Text(string='Work Done')
    parts_replaced = fields.Text(string='Parts Replaced')
    
    # State
    state = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='scheduled', tracking=True)
    
    # Invoice
    invoice_id = fields.Many2one('account.move', string='Vendor Bill', readonly=True)
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('rental.maintenance') or 'New'
        return super(RentalMaintenance, self).create(vals)

    def action_start(self):
        for maintenance in self:
            maintenance.state = 'in_progress'
            maintenance.start_date = fields.Date.today()
            maintenance.vehicle_id.rental_status = 'maintenance'

    def action_complete(self):
        for maintenance in self:
            maintenance.state = 'completed'
            maintenance.completion_date = fields.Date.today()
            # Return vehicle to available if not in other rental
            if maintenance.vehicle_id.rental_status == 'maintenance':
                maintenance.vehicle_id.rental_status = 'available'

    def action_cancel(self):
        for maintenance in self:
            maintenance.state = 'cancelled'
            if maintenance.vehicle_id.rental_status == 'maintenance':
                maintenance.vehicle_id.rental_status = 'available'

    @api.model
    def check_maintenance_schedule(self):
        """Cron job to check for upcoming maintenance"""
        vehicles = self.env['fleet.vehicle'].search([
            ('rental_status', '!=', 'inactive')
        ])
        
        for vehicle in vehicles:
            # Check mileage-based maintenance
            last_service = self.search([
                ('vehicle_id', '=', vehicle.id),
                ('state', '=', 'completed'),
                ('maintenance_type', '=', 'routine'),
            ], limit=1, order='completion_date desc')
            
            if last_service and last_service.next_service_mileage:
                if vehicle.current_mileage >= last_service.next_service_mileage:
                    # Create maintenance alert
                    self.create({
                        'vehicle_id': vehicle.id,
                        'maintenance_type': 'routine',
                        'scheduled_date': fields.Date.today(),
                        'description': 'Scheduled routine service based on mileage',
                    })
