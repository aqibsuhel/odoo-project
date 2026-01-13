# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class RentalContract(models.Model):
    _name = 'rental.contract'
    _description = 'Rental Contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'contract_date desc, id desc'

    name = fields.Char(string='Contract Number', required=True, copy=False, readonly=True, default='New')
    
    # References
    booking_id = fields.Many2one('rental.booking', string='Booking Reference', readonly=True)
    
    # Parties
    customer_id = fields.Many2one('res.partner', string='Customer', required=True, tracking=True,
                                   domain=[('is_rental_customer', '=', True)])
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, tracking=True)
    driver_id = fields.Many2one('rental.driver', string='Assigned Driver')
    
    # Dates
    contract_date = fields.Date(string='Contract Date', required=True, default=fields.Date.today, tracking=True)
    start_date = fields.Datetime(string='Start Date/Time', required=True, tracking=True)
    end_date = fields.Datetime(string='End Date/Time', required=True, tracking=True)
    actual_return_date = fields.Datetime(string='Actual Return Date/Time', tracking=True)
    duration_days = fields.Integer(string='Duration (Days)', compute='_compute_duration', store=True)
    
    # Locations
    pickup_location = fields.Char(string='Pickup Location', required=True)
    dropoff_location = fields.Char(string='Drop-off Location', required=True)
    
    # Vehicle Condition
    initial_mileage = fields.Float(string='Initial Mileage (km)')
    return_mileage = fields.Float(string='Return Mileage (km)')
    mileage_driven = fields.Float(string='Mileage Driven', compute='_compute_mileage_driven', store=True)
    
    fuel_level_pickup = fields.Selection([
        ('empty', 'Empty'),
        ('quarter', '1/4 Tank'),
        ('half', '1/2 Tank'),
        ('three_quarter', '3/4 Tank'),
        ('full', 'Full Tank'),
    ], string='Fuel Level at Pickup', default='full')
    
    fuel_level_return = fields.Selection([
        ('empty', 'Empty'),
        ('quarter', '1/4 Tank'),
        ('half', '1/2 Tank'),
        ('three_quarter', '3/4 Tank'),
        ('full', 'Full Tank'),
    ], string='Fuel Level at Return')
    
    initial_condition = fields.Text(string='Initial Vehicle Condition')
    return_condition = fields.Text(string='Return Vehicle Condition')
    
    # Insurance
    insurance_type = fields.Selection([
        ('basic', 'Basic Insurance'),
        ('standard', 'Standard Insurance'),
        ('premium', 'Premium Insurance'),
        ('comprehensive', 'Comprehensive Insurance'),
    ], string='Insurance Type', default='basic', required=True)
    
    # Add-ons
    addon_ids = fields.Many2many('rental.addon', string='Add-ons')
    
    # Financial
    base_rental_amount = fields.Float(string='Base Rental Amount', compute='_compute_amounts', store=True)
    addon_amount = fields.Float(string='Add-ons Amount', compute='_compute_amounts', store=True)
    insurance_amount = fields.Float(string='Insurance Amount', compute='_compute_amounts', store=True)
    late_fee = fields.Float(string='Late Return Fee', default=0.0)
    damage_fee = fields.Float(string='Damage Fee', default=0.0)
    fuel_fee = fields.Float(string='Fuel Charge', default=0.0)
    other_charges = fields.Float(string='Other Charges', default=0.0)
    discount_amount = fields.Float(string='Discount')
    total_amount = fields.Float(string='Total Amount', compute='_compute_amounts', store=True, tracking=True)
    deposit_amount = fields.Float(string='Security Deposit', required=True)
    deposit_refunded = fields.Boolean(string='Deposit Refunded', default=False)
    
    # Invoicing
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True)
    invoice_count = fields.Integer(string='Invoice Count', compute='_compute_invoice_count')
    
    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)
    
    # Terms & Conditions
    terms_conditions = fields.Html(string='Terms & Conditions')
    
    # Late Return
    is_late_return = fields.Boolean(string='Late Return', compute='_compute_late_return', store=True)
    late_days = fields.Integer(string='Days Late', compute='_compute_late_return', store=True)
    
    # Company
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    
    # Signatures
    customer_signature = fields.Binary(string='Customer Signature')
    company_signature = fields.Binary(string='Company Representative Signature')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('rental.contract') or 'New'
        return super(RentalContract, self).create(vals)

    @api.depends('start_date', 'end_date')
    def _compute_duration(self):
        for contract in self:
            if contract.start_date and contract.end_date:
                delta = contract.end_date - contract.start_date
                contract.duration_days = delta.days + 1
            else:
                contract.duration_days = 0

    @api.depends('initial_mileage', 'return_mileage')
    def _compute_mileage_driven(self):
        for contract in self:
            if contract.return_mileage and contract.initial_mileage:
                contract.mileage_driven = contract.return_mileage - contract.initial_mileage
            else:
                contract.mileage_driven = 0.0

    @api.depends('actual_return_date', 'end_date')
    def _compute_late_return(self):
        for contract in self:
            if contract.actual_return_date and contract.end_date:
                if contract.actual_return_date > contract.end_date:
                    delta = contract.actual_return_date - contract.end_date
                    contract.is_late_return = True
                    contract.late_days = delta.days
                else:
                    contract.is_late_return = False
                    contract.late_days = 0
            else:
                contract.is_late_return = False
                contract.late_days = 0

    @api.depends('duration_days', 'vehicle_id', 'addon_ids', 'insurance_type', 
                 'late_fee', 'damage_fee', 'fuel_fee', 'other_charges', 'discount_amount')
    def _compute_amounts(self):
        for contract in self:
            # Base rental
            if contract.vehicle_id and contract.duration_days > 0:
                is_corporate = contract.customer_id.customer_type == 'corporate'
                contract.base_rental_amount = contract.vehicle_id.vehicle_category_id.get_price_for_duration(
                    contract.duration_days, is_corporate
                )
            else:
                contract.base_rental_amount = 0.0
            
            # Add-ons
            contract.addon_amount = sum(
                addon.price * contract.duration_days for addon in contract.addon_ids
            )
            
            # Insurance
            insurance_rates = {
                'basic': 10.0,
                'standard': 20.0,
                'premium': 30.0,
                'comprehensive': 50.0,
            }
            daily_rate = insurance_rates.get(contract.insurance_type, 0.0)
            contract.insurance_amount = daily_rate * contract.duration_days
            
            # Total
            contract.total_amount = (
                contract.base_rental_amount +
                contract.addon_amount +
                contract.insurance_amount +
                contract.late_fee +
                contract.damage_fee +
                contract.fuel_fee +
                contract.other_charges -
                contract.discount_amount
            )

    @api.depends('invoice_id')
    def _compute_invoice_count(self):
        for contract in self:
            contract.invoice_count = 1 if contract.invoice_id else 0

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for contract in self:
            if contract.start_date and contract.end_date:
                if contract.end_date <= contract.start_date:
                    raise ValidationError(_('End date must be after start date!'))

    @api.constrains('return_mileage', 'initial_mileage')
    def _check_mileage(self):
        for contract in self:
            if contract.return_mileage and contract.initial_mileage:
                if contract.return_mileage < contract.initial_mileage:
                    raise ValidationError(_('Return mileage cannot be less than initial mileage!'))

    def action_confirm(self):
        for contract in self:
            contract.state = 'confirmed'
            contract.vehicle_id.rental_status = 'reserved'
            
            # Update booking state if exists
            if contract.booking_id:
                contract.booking_id.state = 'confirmed'

    def action_start_rental(self):
        """Called when vehicle is handed over to customer"""
        return {
            'name': _('Vehicle Handover'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.handover.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
            }
        }

    def action_complete_handover(self, initial_mileage, fuel_level, condition_notes):
        """Complete the vehicle handover process"""
        self.ensure_one()
        
        self.write({
            'initial_mileage': initial_mileage,
            'fuel_level_pickup': fuel_level,
            'initial_condition': condition_notes,
            'state': 'ongoing',
        })
        
        # Update vehicle status
        self.vehicle_id.write({
            'rental_status': 'rented',
            'current_mileage': initial_mileage,
        })
        
        # Update booking if exists
        if self.booking_id:
            self.booking_id.state = 'ongoing'

    def action_return_vehicle(self):
        """Called when customer returns vehicle"""
        return {
            'name': _('Vehicle Return'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.return.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
            }
        }

    def action_complete_return(self, return_mileage, fuel_level, condition_notes, 
                               damage_fee=0.0, fuel_fee=0.0, other_charges=0.0):
        """Complete the vehicle return process"""
        self.ensure_one()
        
        self.write({
            'actual_return_date': fields.Datetime.now(),
            'return_mileage': return_mileage,
            'fuel_level_return': fuel_level,
            'return_condition': condition_notes,
            'damage_fee': damage_fee,
            'fuel_fee': fuel_fee,
            'other_charges': other_charges,
        })
        
        # Calculate late fee if applicable
        if self.is_late_return:
            daily_rate = self.base_rental_amount / self.duration_days
            self.late_fee = daily_rate * self.late_days * 1.5  # 150% of daily rate
        
        # Update vehicle
        self.vehicle_id.write({
            'rental_status': 'available',
            'current_mileage': return_mileage,
        })
        
        # Create invoice
        self.action_create_invoice()
        
        # Complete contract
        self.state = 'completed'
        
        # Update booking if exists
        if self.booking_id:
            self.booking_id.state = 'completed'

    def action_cancel(self):
        for contract in self:
            if contract.state == 'ongoing':
                raise UserError(_('Cannot cancel an ongoing rental!'))
            
            contract.state = 'cancelled'
            
            # Release vehicle
            if contract.vehicle_id.rental_status in ['reserved', 'rented']:
                contract.vehicle_id.rental_status = 'available'
            
            # Update booking
            if contract.booking_id:
                contract.booking_id.state = 'cancelled'

    def action_create_invoice(self):
        """Create customer invoice"""
        self.ensure_one()
        
        if self.invoice_id:
            raise UserError(_('Invoice already exists for this contract!'))
        
        invoice_lines = []
        
        # Rental amount
        invoice_lines.append((0, 0, {
            'name': _('Vehicle Rental: %s (%d days)') % (self.vehicle_id.name, self.duration_days),
            'quantity': 1,
            'price_unit': self.base_rental_amount,
        }))
        
        # Add-ons
        for addon in self.addon_ids:
            invoice_lines.append((0, 0, {
                'name': _('%s (%d days)') % (addon.name, self.duration_days),
                'quantity': 1,
                'price_unit': addon.price * self.duration_days,
            }))
        
        # Insurance
        if self.insurance_amount > 0:
            invoice_lines.append((0, 0, {
                'name': _('Insurance: %s') % dict(self._fields['insurance_type'].selection).get(self.insurance_type),
                'quantity': 1,
                'price_unit': self.insurance_amount,
            }))
        
        # Additional charges
        if self.late_fee > 0:
            invoice_lines.append((0, 0, {
                'name': _('Late Return Fee (%d days)') % self.late_days,
                'quantity': 1,
                'price_unit': self.late_fee,
            }))
        
        if self.damage_fee > 0:
            invoice_lines.append((0, 0, {
                'name': _('Damage Charges'),
                'quantity': 1,
                'price_unit': self.damage_fee,
            }))
        
        if self.fuel_fee > 0:
            invoice_lines.append((0, 0, {
                'name': _('Fuel Charges'),
                'quantity': 1,
                'price_unit': self.fuel_fee,
            }))
        
        # Create invoice
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.customer_id.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': invoice_lines,
            'narration': _('Rental Contract: %s') % self.name,
        })
        
        self.invoice_id = invoice.id
        
        return {
            'name': _('Customer Invoice'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_invoice(self):
        self.ensure_one()
        return {
            'name': _('Invoice'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_print_contract(self):
        return self.env.ref('car_rental_management.action_report_rental_contract').report_action(self)
