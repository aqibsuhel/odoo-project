# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    # Rental Status
    rental_status = fields.Selection([
        ('available', 'Available'),
        ('reserved', 'Reserved'),
        ('rented', 'Rented'),
        ('maintenance', 'Under Maintenance'),
        ('accident', 'Accident'),
        ('inactive', 'Inactive'),
    ], string='Rental Status', default='available', tracking=True)
    
    # Vehicle Category
    vehicle_category_id = fields.Many2one(
        'rental.vehicle.category',
        string='Vehicle Category',
        required=True
    )
    
    # Financial Information
    purchase_cost = fields.Float(string='Purchase Cost', tracking=True)
    purchase_date = fields.Date(string='Purchase Date', tracking=True)
    daily_rate = fields.Float(string='Daily Rental Rate', compute='_compute_rental_rates', store=True)
    weekly_rate = fields.Float(string='Weekly Rental Rate', compute='_compute_rental_rates', store=True)
    monthly_rate = fields.Float(string='Monthly Rental Rate', compute='_compute_rental_rates', store=True)
    
    # Vehicle Specifications
    plate_number = fields.Char(string='Plate Number', required=True, tracking=True)
    chassis_number = fields.Char(string='Chassis Number', tracking=True)
    current_mileage = fields.Float(string='Current Mileage (km)', tracking=True)
    fuel_type = fields.Selection([
        ('gasoline', 'Gasoline'),
        ('diesel', 'Diesel'),
        ('electric', 'Electric'),
        ('hybrid', 'Hybrid'),
    ], string='Fuel Type', required=True)
    
    transmission = fields.Selection([
        ('manual', 'Manual'),
        ('automatic', 'Automatic'),
    ], string='Transmission', default='automatic')
    
    color = fields.Char(string='Color')
    seats = fields.Integer(string='Number of Seats', default=5)
    doors = fields.Integer(string='Number of Doors', default=4)
    
    # Rental Relations
    booking_ids = fields.One2many('rental.booking', 'vehicle_id', string='Bookings')
    contract_ids = fields.One2many('rental.contract', 'vehicle_id', string='Rental Contracts')
    maintenance_ids = fields.One2many('rental.maintenance', 'vehicle_id', string='Maintenance Records')
    insurance_ids = fields.One2many('rental.insurance', 'vehicle_id', string='Insurance Policies')
    accident_ids = fields.One2many('rental.accident', 'vehicle_id', string='Accident Records')
    
    # Statistics
    total_rentals = fields.Integer(string='Total Rentals', compute='_compute_rental_stats')
    total_revenue = fields.Float(string='Total Revenue', compute='_compute_rental_stats')
    utilization_rate = fields.Float(string='Utilization Rate (%)', compute='_compute_utilization_rate')
    
    # Current Rental Info
    current_contract_id = fields.Many2one('rental.contract', string='Current Contract', compute='_compute_current_contract')
    current_customer_id = fields.Many2one('res.partner', string='Current Customer', compute='_compute_current_contract')
    
    # Availability
    is_available_for_booking = fields.Boolean(string='Available for Booking', compute='_compute_availability')
    next_available_date = fields.Date(string='Next Available Date', compute='_compute_next_available')

    _sql_constraints = [
        ('plate_number_unique', 'UNIQUE(plate_number)', 'Plate number must be unique!'),
        ('chassis_number_unique', 'UNIQUE(chassis_number)', 'Chassis number must be unique!'),
    ]

    @api.depends('vehicle_category_id', 'vehicle_category_id.daily_rate', 'vehicle_category_id.weekly_rate', 'vehicle_category_id.monthly_rate')
    def _compute_rental_rates(self):
        for vehicle in self:
            if vehicle.vehicle_category_id:
                vehicle.daily_rate = vehicle.vehicle_category_id.daily_rate
                vehicle.weekly_rate = vehicle.vehicle_category_id.weekly_rate
                vehicle.monthly_rate = vehicle.vehicle_category_id.monthly_rate
            else:
                vehicle.daily_rate = 0.0
                vehicle.weekly_rate = 0.0
                vehicle.monthly_rate = 0.0

    @api.depends('contract_ids', 'contract_ids.state', 'contract_ids.total_amount')
    def _compute_rental_stats(self):
        for vehicle in self:
            completed_contracts = vehicle.contract_ids.filtered(lambda c: c.state == 'completed')
            vehicle.total_rentals = len(completed_contracts)
            vehicle.total_revenue = sum(completed_contracts.mapped('total_amount'))

    @api.depends('contract_ids', 'contract_ids.state')
    def _compute_current_contract(self):
        for vehicle in self:
            active_contract = vehicle.contract_ids.filtered(
                lambda c: c.state in ['ongoing', 'confirmed']
            )
            if active_contract:
                vehicle.current_contract_id = active_contract[0]
                vehicle.current_customer_id = active_contract[0].customer_id
            else:
                vehicle.current_contract_id = False
                vehicle.current_customer_id = False

    @api.depends('rental_status', 'maintenance_ids', 'insurance_ids')
    def _compute_availability(self):
        for vehicle in self:
            # Check basic status
            if vehicle.rental_status not in ['available', 'reserved']:
                vehicle.is_available_for_booking = False
                continue
            
            # Check active maintenance
            active_maintenance = vehicle.maintenance_ids.filtered(
                lambda m: m.state in ['scheduled', 'in_progress']
            )
            if active_maintenance:
                vehicle.is_available_for_booking = False
                continue
            
            # Check insurance validity
            valid_insurance = vehicle.insurance_ids.filtered(
                lambda i: i.state == 'active' and i.expiry_date >= fields.Date.today()
            )
            if not valid_insurance:
                vehicle.is_available_for_booking = False
                continue
            
            vehicle.is_available_for_booking = True

    @api.depends('booking_ids', 'booking_ids.state', 'booking_ids.end_date')
    def _compute_next_available(self):
        today = fields.Date.today()
        for vehicle in self:
            future_bookings = vehicle.booking_ids.filtered(
                lambda b: b.state in ['confirmed', 'ongoing'] and b.end_date >= today
            ).sorted('end_date')
            
            if future_bookings:
                vehicle.next_available_date = future_bookings[-1].end_date
            else:
                vehicle.next_available_date = today

    def _compute_utilization_rate(self):
        """Calculate vehicle utilization rate for last 90 days"""
        for vehicle in self:
            end_date = fields.Date.today()
            start_date = end_date - fields.timedelta(days=90)
            
            contracts = self.env['rental.contract'].search([
                ('vehicle_id', '=', vehicle.id),
                ('state', '=', 'completed'),
                ('start_date', '>=', start_date),
                ('end_date', '<=', end_date),
            ])
            
            total_days = 90
            rented_days = sum(
                (contract.end_date - contract.start_date).days + 1
                for contract in contracts
            )
            
            vehicle.utilization_rate = (rented_days / total_days * 100) if total_days > 0 else 0.0

    def action_view_bookings(self):
        self.ensure_one()
        return {
            'name': _('Bookings'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.booking',
            'view_mode': 'tree,form',
            'domain': [('vehicle_id', '=', self.id)],
            'context': {'default_vehicle_id': self.id},
        }

    def action_view_contracts(self):
        self.ensure_one()
        return {
            'name': _('Rental Contracts'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.contract',
            'view_mode': 'tree,form',
            'domain': [('vehicle_id', '=', self.id)],
            'context': {'default_vehicle_id': self.id},
        }

    def action_set_available(self):
        for vehicle in self:
            vehicle.rental_status = 'available'

    def action_set_maintenance(self):
        for vehicle in self:
            vehicle.rental_status = 'maintenance'

    def action_set_inactive(self):
        for vehicle in self:
            vehicle.rental_status = 'inactive'

    @api.constrains('current_mileage')
    def _check_mileage(self):
        for vehicle in self:
            if vehicle.current_mileage < 0:
                raise ValidationError(_('Mileage cannot be negative!'))
