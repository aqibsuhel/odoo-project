# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Customer Type
    is_rental_customer = fields.Boolean(string='Is Rental Customer', default=False)
    customer_type = fields.Selection([
        ('individual', 'Individual'),
        ('corporate', 'Corporate'),
    ], string='Customer Type', default='individual')
    
    # Identification Documents
    national_id = fields.Char(string='National ID')
    iqama_number = fields.Char(string='Iqama Number')
    passport_number = fields.Char(string='Passport Number')
    passport_expiry = fields.Date(string='Passport Expiry Date')
    
    # Driving License
    license_number = fields.Char(string='Driving License Number')
    license_issue_date = fields.Date(string='License Issue Date')
    license_expiry_date = fields.Date(string='License Expiry Date')
    license_country_id = fields.Many2one('res.country', string='License Issuing Country')
    license_state = fields.Selection([
        ('valid', 'Valid'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
    ], string='License Status', compute='_compute_license_state', store=True)
    
    # Corporate Details
    company_registration = fields.Char(string='Company Registration Number')
    tax_registration = fields.Char(string='Tax Registration Number')
    
    # Rental Status
    is_blacklisted = fields.Boolean(string='Blacklisted', default=False, tracking=True)
    blacklist_reason = fields.Text(string='Blacklist Reason')
    blacklist_date = fields.Date(string='Blacklist Date')
    
    # Rental Relations
    booking_ids = fields.One2many('rental.booking', 'customer_id', string='Bookings')
    contract_ids = fields.One2many('rental.contract', 'customer_id', string='Rental Contracts')
    
    # Statistics
    total_bookings = fields.Integer(string='Total Bookings', compute='_compute_rental_stats')
    total_contracts = fields.Integer(string='Total Contracts', compute='_compute_rental_stats')
    total_spent = fields.Float(string='Total Spent', compute='_compute_rental_stats')
    active_contracts = fields.Integer(string='Active Contracts', compute='_compute_rental_stats')
    late_returns = fields.Integer(string='Late Returns', compute='_compute_rental_stats')
    
    # Ratings
    customer_rating = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent'),
    ], string='Customer Rating')
    
    # Payment Terms
    default_payment_term_id = fields.Many2one('account.payment.term', string='Default Payment Terms')

    @api.depends('license_expiry_date')
    def _compute_license_state(self):
        today = fields.Date.today()
        for partner in self:
            if not partner.license_expiry_date:
                partner.license_state = False
            elif partner.license_expiry_date < today:
                partner.license_state = 'expired'
            else:
                partner.license_state = 'valid'

    @api.depends('booking_ids', 'contract_ids', 'contract_ids.state', 'contract_ids.total_amount')
    def _compute_rental_stats(self):
        for partner in self:
            partner.total_bookings = len(partner.booking_ids)
            partner.total_contracts = len(partner.contract_ids)
            partner.active_contracts = len(
                partner.contract_ids.filtered(lambda c: c.state in ['confirmed', 'ongoing'])
            )
            partner.total_spent = sum(
                partner.contract_ids.filtered(lambda c: c.state == 'completed').mapped('total_amount')
            )
            partner.late_returns = len(
                partner.contract_ids.filtered(lambda c: c.is_late_return)
            )

    def action_blacklist(self):
        return {
            'name': _('Blacklist Customer'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.blacklist.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_partner_id': self.id,
            }
        }

    def action_remove_blacklist(self):
        for partner in self:
            partner.is_blacklisted = False
            partner.blacklist_reason = False
            partner.blacklist_date = False

    def action_view_bookings(self):
        self.ensure_one()
        return {
            'name': _('Customer Bookings'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.booking',
            'view_mode': 'tree,form',
            'domain': [('customer_id', '=', self.id)],
            'context': {'default_customer_id': self.id},
        }

    def action_view_contracts(self):
        self.ensure_one()
        return {
            'name': _('Rental Contracts'),
            'type': 'ir.actions.act_window',
            'res_model': 'rental.contract',
            'view_mode': 'tree,form',
            'domain': [('customer_id', '=', self.id)],
            'context': {'default_customer_id': self.id},
        }

    def check_rental_eligibility(self):
        """Check if customer is eligible to rent a vehicle"""
        self.ensure_one()
        
        errors = []
        
        # Check blacklist status
        if self.is_blacklisted:
            errors.append(_('Customer is blacklisted: %s') % self.blacklist_reason)
        
        # Check license validity
        if not self.license_number:
            errors.append(_('No driving license on record'))
        elif self.license_state == 'expired':
            errors.append(_('Driving license has expired'))
        elif self.license_state == 'suspended':
            errors.append(_('Driving license is suspended'))
        
        # Check for unpaid invoices
        unpaid_invoices = self.env['account.move'].search([
            ('partner_id', '=', self.id),
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('payment_state', 'in', ['not_paid', 'partial']),
        ])
        if unpaid_invoices:
            errors.append(_('Customer has %d unpaid invoice(s)') % len(unpaid_invoices))
        
        return {
            'eligible': len(errors) == 0,
            'errors': errors,
        }

    @api.constrains('license_expiry_date')
    def _check_license_expiry(self):
        for partner in self:
            if partner.is_rental_customer and partner.license_issue_date and partner.license_expiry_date:
                if partner.license_expiry_date <= partner.license_issue_date:
                    raise ValidationError(_('License expiry date must be after issue date!'))
