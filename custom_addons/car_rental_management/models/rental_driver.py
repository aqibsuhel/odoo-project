# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalDriver(models.Model):
    _name = 'rental.driver'
    _description = 'Rental Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Driver Name', required=True, tracking=True)
    
    # Personal Information
    employee_id = fields.Many2one('hr.employee', string='Employee Record')
    phone = fields.Char(string='Phone', required=True)
    email = fields.Char(string='Email')
    address = fields.Text(string='Address')
    
    # License Information
    license_number = fields.Char(string='License Number', required=True, tracking=True)
    license_type = fields.Selection([
        ('private', 'Private'),
        ('commercial', 'Commercial'),
        ('heavy', 'Heavy Vehicle'),
    ], string='License Type', default='private', required=True)
    license_issue_date = fields.Date(string='License Issue Date')
    license_expiry_date = fields.Date(string='License Expiry Date', required=True, tracking=True)
    license_state = fields.Selection([
        ('valid', 'Valid'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
    ], string='License Status', compute='_compute_license_state', store=True)
    
    # Work Details
    date_joined = fields.Date(string='Date Joined')
    employment_type = fields.Selection([
        ('full_time', 'Full Time'),
        ('part_time', 'Part Time'),
        ('contract', 'Contract'),
    ], string='Employment Type', default='full_time')
    
    # Salary/Payment
    payment_type = fields.Selection([
        ('monthly', 'Monthly Salary'),
        ('per_trip', 'Per Trip'),
        ('hourly', 'Hourly'),
    ], string='Payment Type', default='monthly')
    monthly_salary = fields.Float(string='Monthly Salary')
    per_trip_rate = fields.Float(string='Per Trip Rate')
    hourly_rate = fields.Float(string='Hourly Rate')
    
    # Availability
    available = fields.Boolean(string='Available', default=True, tracking=True)
    current_booking_id = fields.Many2one('rental.booking', string='Current Booking', compute='_compute_current_booking')
    
    # Statistics
    total_trips = fields.Integer(string='Total Trips', compute='_compute_statistics')
    total_earnings = fields.Float(string='Total Earnings', compute='_compute_statistics')
    rating = fields.Float(string='Average Rating', digits=(2, 1))
    
    # Bookings & Contracts
    booking_ids = fields.One2many('rental.booking', 'driver_id', string='Bookings')
    contract_ids = fields.One2many('rental.contract', 'driver_id', string='Rental Contracts')
    
    # Status
    active = fields.Boolean(string='Active', default=True)
    
    # Notes
    notes = fields.Text(string='Notes')
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    _sql_constraints = [
        ('license_number_unique', 'UNIQUE(license_number)', 'License number must be unique!'),
    ]

    @api.depends('license_expiry_date')
    def _compute_license_state(self):
        today = fields.Date.today()
        for driver in self:
            if not driver.license_expiry_date:
                driver.license_state = False
            elif driver.license_expiry_date < today:
                driver.license_state = 'expired'
            else:
                driver.license_state = 'valid'

    @api.depends('booking_ids', 'booking_ids.state')
    def _compute_current_booking(self):
        for driver in self:
            active_booking = driver.booking_ids.filtered(
                lambda b: b.state in ['confirmed', 'ongoing']
            )
            driver.current_booking_id = active_booking[0] if active_booking else False

    @api.depends('contract_ids', 'contract_ids.state')
    def _compute_statistics(self):
        for driver in self:
            completed_contracts = driver.contract_ids.filtered(lambda c: c.state == 'completed')
            driver.total_trips = len(completed_contracts)
            
            # Calculate earnings based on payment type
            if driver.payment_type == 'per_trip':
                driver.total_earnings = len(completed_contracts) * driver.per_trip_rate
            else:
                driver.total_earnings = 0.0  # For monthly/hourly, it's tracked separately

    @api.constrains('license_expiry_date', 'license_issue_date')
    def _check_license_dates(self):
        for driver in self:
            if driver.license_issue_date and driver.license_expiry_date:
                if driver.license_expiry_date <= driver.license_issue_date:
                    raise ValidationError(_('License expiry date must be after issue date!'))

    def action_set_unavailable(self):
        for driver in self:
            driver.available = False

    def action_set_available(self):
        for driver in self:
            if driver.license_state == 'valid':
                driver.available = True
            else:
                raise ValidationError(_('Cannot set driver as available: license is not valid!'))

    @api.model
    def check_license_expiry(self):
        """Cron job to check for expiring licenses"""
        today = fields.Date.today()
        warning_date = today + fields.timedelta(days=30)
        
        expiring_soon = self.search([
            ('active', '=', True),
            ('license_expiry_date', '<=', warning_date),
            ('license_expiry_date', '>=', today),
        ])
        
        for driver in expiring_soon:
            driver.activity_schedule(
                'mail.mail_activity_data_warning',
                summary=_('Driver License Expiring Soon'),
                note=_('Driver %s license will expire on %s') % (driver.name, driver.license_expiry_date),
            )
