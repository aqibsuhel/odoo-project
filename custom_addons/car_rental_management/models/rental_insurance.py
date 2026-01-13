# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RentalInsurance(models.Model):
    _name = 'rental.insurance'
    _description = 'Vehicle Insurance'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'expiry_date desc'

    name = fields.Char(string='Insurance Reference', required=True, copy=False, readonly=True, default='New')
    
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, tracking=True)
    
    # Insurance Details
    policy_number = fields.Char(string='Policy Number', required=True, tracking=True)
    insurance_company = fields.Char(string='Insurance Company', required=True)
    insurance_type = fields.Selection([
        ('third_party', 'Third Party'),
        ('comprehensive', 'Comprehensive'),
        ('collision', 'Collision'),
    ], string='Insurance Type', required=True)
    
    # Dates
    start_date = fields.Date(string='Start Date', required=True, tracking=True)
    expiry_date = fields.Date(string='Expiry Date', required=True, tracking=True)
    days_to_expiry = fields.Integer(string='Days to Expiry', compute='_compute_days_to_expiry')
    
    # Coverage
    coverage_amount = fields.Float(string='Coverage Amount')
    deductible_amount = fields.Float(string='Deductible Amount')
    
    # Premium
    premium_amount = fields.Float(string='Premium Amount', required=True)
    payment_frequency = fields.Selection([
        ('annual', 'Annual'),
        ('semi_annual', 'Semi-Annual'),
        ('quarterly', 'Quarterly'),
        ('monthly', 'Monthly'),
    ], string='Payment Frequency', default='annual')
    
    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True, compute='_compute_state', store=True)
    
    # Documents
    document_ids = fields.Many2many('ir.attachment', string='Insurance Documents')
    
    # Notes
    notes = fields.Text(string='Notes')
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    _sql_constraints = [
        ('policy_number_unique', 'UNIQUE(policy_number)', 'Policy number must be unique!'),
    ]

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('rental.insurance') or 'New'
        return super(RentalInsurance, self).create(vals)

    @api.depends('expiry_date')
    def _compute_days_to_expiry(self):
        today = fields.Date.today()
        for insurance in self:
            if insurance.expiry_date:
                delta = insurance.expiry_date - today
                insurance.days_to_expiry = delta.days
            else:
                insurance.days_to_expiry = 0

    @api.depends('start_date', 'expiry_date')
    def _compute_state(self):
        today = fields.Date.today()
        for insurance in self:
            if insurance.state == 'cancelled':
                continue
            elif insurance.state == 'draft':
                if insurance.start_date and insurance.start_date <= today:
                    insurance.state = 'active'
            elif insurance.expiry_date and insurance.expiry_date < today:
                insurance.state = 'expired'
            elif insurance.start_date and insurance.start_date <= today <= insurance.expiry_date:
                insurance.state = 'active'

    @api.constrains('start_date', 'expiry_date')
    def _check_dates(self):
        for insurance in self:
            if insurance.expiry_date <= insurance.start_date:
                raise ValidationError(_('Expiry date must be after start date!'))

    def action_activate(self):
        for insurance in self:
            insurance.state = 'active'

    def action_cancel(self):
        for insurance in self:
            insurance.state = 'cancelled'

    @api.model
    def check_expiring_insurance(self):
        """Cron job to check for expiring insurance and send alerts"""
        today = fields.Date.today()
        warning_date = today + fields.timedelta(days=30)
        
        expiring_soon = self.search([
            ('state', '=', 'active'),
            ('expiry_date', '<=', warning_date),
            ('expiry_date', '>=', today),
        ])
        
        for insurance in expiring_soon:
            # Create activity or send notification
            insurance.activity_schedule(
                'mail.mail_activity_data_warning',
                summary=_('Insurance Expiring Soon'),
                note=_('Insurance policy %s for vehicle %s will expire on %s') % (
                    insurance.policy_number,
                    insurance.vehicle_id.name,
                    insurance.expiry_date
                ),
            )
