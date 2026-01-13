# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import timedelta


class RentalBooking(models.Model):
    _name = 'rental.booking'
    _description = 'Vehicle Rental Booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'booking_date desc, id desc'

    name = fields.Char(string='Booking Reference', required=True, copy=False, readonly=True, default='New')
    
    # Customer & Vehicle
    customer_id = fields.Many2one('res.partner', string='Customer', required=True, tracking=True,
                                   domain=[('is_rental_customer', '=', True)])
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, tracking=True)
    vehicle_category_id = fields.Many2one('rental.vehicle.category', string='Vehicle Category',
                                          related='vehicle_id.vehicle_category_id', store=True)
    
    # Booking Details
    booking_date = fields.Datetime(string='Booking Date', required=True, default=fields.Datetime.now, tracking=True)
    start_date = fields.Datetime(string='Pickup Date/Time', required=True, tracking=True)
    end_date = fields.Datetime(string='Return Date/Time', required=True, tracking=True)
    duration_days = fields.Integer(string='Duration (Days)', compute='_compute_duration', store=True)
    
    # Locations
    pickup_location = fields.Char(string='Pickup Location', required=True)
    dropoff_location = fields.Char(string='Drop-off Location', required=True)
    
    # Pricing
    base_price = fields.Float(string='Base Price', compute='_compute_pricing', store=True)
    addon_price = fields.Float(string='Add-ons Price', compute='_compute_pricing', store=True)
    discount_amount = fields.Float(string='Discount Amount')
    total_amount = fields.Float(string='Total Amount', compute='_compute_pricing', store=True, tracking=True)
    deposit_amount = fields.Float(string='Security Deposit', compute='_compute_deposit', store=True)
    
    # Add-ons
    addon_ids = fields.Many2many('rental.addon', string='Add-ons')
    driver_required = fields.Boolean(string='Driver Required')
    driver_id = fields.Many2one('rental.driver', string='Assigned Driver')
    
    # Insurance
    insurance_type = fields.Selection([
        ('basic', 'Basic Insurance'),
        ('standard', 'Standard Insurance'),
        ('premium', 'Premium Insurance'),
        ('comprehensive', 'Comprehensive Insurance'),
    ], string='Insurance Type', default='basic', required=True)
    insurance_cost = fields.Float(string='Insurance Cost', compute='_compute_insurance_cost', store=True)
    
    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)
    
    # Contract Reference
    contract_id = fields.Many2one('rental.contract', string='Rental Contract', readonly=True)
    
    # Notes
    notes = fields.Text(string='Internal Notes')
    customer_notes = fields.Text(string='Customer Notes')
    
    # Company
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    
    # Payment
    payment_status = fields.Selection([
        ('pending', 'Pending'),
        ('partial', 'Partially Paid'),
        ('paid', 'Fully Paid'),
    ], string='Payment Status', default='pending', tracking=True)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('rental.booking') or 'New'
        return super(RentalBooking, self).create(vals)

    @api.depends('start_date', 'end_date')
    def _compute_duration(self):
        for booking in self:
            if booking.start_date and booking.end_date:
                delta = booking.end_date - booking.start_date
                booking.duration_days = delta.days + 1  # Include both start and end day
            else:
                booking.duration_days = 0

    @api.depends('vehicle_id', 'duration_days', 'customer_id', 'addon_ids', 'discount_amount')
    def _compute_pricing(self):
        for booking in self:
            if booking.vehicle_id and booking.duration_days > 0:
                # Get base price from category
                is_corporate = booking.customer_id.customer_type == 'corporate'
                booking.base_price = booking.vehicle_id.vehicle_category_id.get_price_for_duration(
                    booking.duration_days, is_corporate
                )
                
                # Calculate addon price
                booking.addon_price = sum(
                    addon.price * booking.duration_days for addon in booking.addon_ids
                )
                
                # Calculate total
                booking.total_amount = booking.base_price + booking.addon_price + booking.insurance_cost - booking.discount_amount
            else:
                booking.base_price = 0.0
                booking.addon_price = 0.0
                booking.total_amount = 0.0

    @api.depends('vehicle_id')
    def _compute_deposit(self):
        for booking in self:
            if booking.vehicle_id and booking.vehicle_id.vehicle_category_id:
                booking.deposit_amount = booking.vehicle_id.vehicle_category_id.deposit_amount
            else:
                booking.deposit_amount = 0.0

    @api.depends('insurance_type', 'duration_days')
    def _compute_insurance_cost(self):
        insurance_rates = {
            'basic': 10.0,
            'standard': 20.0,
            'premium': 30.0,
            'comprehensive': 50.0,
        }
        for booking in self:
            daily_rate = insurance_rates.get(booking.insurance_type, 0.0)
            booking.insurance_cost = daily_rate * booking.duration_days

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for booking in self:
            if booking.start_date and booking.end_date:
                if booking.end_date <= booking.start_date:
                    raise ValidationError(_('Return date must be after pickup date!'))
                
                # Check if start date is in the past
                if booking.start_date < fields.Datetime.now() and booking.state == 'draft':
                    raise ValidationError(_('Pickup date cannot be in the past!'))

    @api.constrains('vehicle_id', 'start_date', 'end_date', 'state')
    def _check_vehicle_availability(self):
        for booking in self:
            if booking.state != 'cancelled' and booking.vehicle_id and booking.start_date and booking.end_date:
                # Check for overlapping bookings
                overlapping = self.search([
                    ('id', '!=', booking.id),
                    ('vehicle_id', '=', booking.vehicle_id.id),
                    ('state', 'in', ['confirmed', 'ongoing']),
                    '|',
                    '&', ('start_date', '<=', booking.start_date), ('end_date', '>=', booking.start_date),
                    '&', ('start_date', '<=', booking.end_date), ('end_date', '>=', booking.end_date),
                ])
                if overlapping:
                    raise ValidationError(_(
                        'Vehicle %s is already booked for the selected period!\n'
                        'Conflicting booking: %s'
                    ) % (booking.vehicle_id.name, overlapping[0].name))

    def action_confirm(self):
        for booking in self:
            # Check customer eligibility
            eligibility = booking.customer_id.check_rental_eligibility()
            if not eligibility['eligible']:
                raise UserError(_('Customer is not eligible to rent:\n%s') % '\n'.join(eligibility['errors']))
            
            # Update vehicle status
            booking.vehicle_id.rental_status = 'reserved'
            booking.state = 'confirmed'

    def action_cancel(self):
        for booking in self:
            if booking.contract_id:
                raise UserError(_('Cannot cancel booking with an active contract!'))
            
            # Release vehicle
            if booking.vehicle_id.rental_status == 'reserved':
                booking.vehicle_id.rental_status = 'available'
            
            booking.state = 'cancelled'

    def action_create_contract(self):
        self.ensure_one()
        
        if self.state != 'confirmed':
            raise UserError(_('Only confirmed bookings can be converted to contracts!'))
        
        # Create rental contract
        contract = self.env['rental.contract'].create({
            'booking_id': self.id,
            'customer_id': self.customer_id.id,
            'vehicle_id': self.vehicle_id.id,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'pickup_location': self.pickup_location,
            'dropoff_location': self.dropoff_location,
            'insurance_type': self.insurance_type,
            'addon_ids': [(6, 0, self.addon_ids.ids)],
            'driver_id': self.driver_id.id if self.driver_id else False,
            'deposit_amount': self.deposit_amount,
        })
        
        self.contract_id = contract.id
        
        return {
            'name': _('Rental Contract'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.contract',
            'res_id': contract.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_contract(self):
        self.ensure_one()
        return {
            'name': _('Rental Contract'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.contract',
            'res_id': self.contract_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
