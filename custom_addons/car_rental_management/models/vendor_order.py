# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime


class VendorOrder(models.Model):
    _name = 'vendor.order'
    _description = 'Vendor Vehicle Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'order_date desc, id desc'
    _rec_name = 'system_order_number'

    # Order Information
    system_order_number = fields.Char(
        string='System Order Number',
        required=True,
        help='Order number from your system'
    )
    order_date = fields.Date(
        string='Order Date',
        required=True,
        default=fields.Date.today
    )

    # Vendor Information
    vendor_id = fields.Many2one(
        'res.partner',
        string='Vendor',
        required=True,
        domain=[('is_vendor', '=', True)]
    )
    vendor_name = fields.Char(
        string='Vendor Name',
        related='vendor_id.name',
        store=True
    )

    # Vehicle Information
    brand = fields.Char(
        string='Brand',
        required=True,
        help='Vehicle brand (Chevrolet, KIA, etc.)'
    )
    car_type = fields.Char(
        string='Car Type',
        required=True,
        help='Model/Type (Tahoe, Sportage, etc.)'
    )
    color = fields.Char(
        string='Color',
        required=True
    )
    model_year = fields.Char(
        string='Model Year',
        required=True
    )

    # Order Status
    state = fields.Selection([
        ('ordered', 'Ordered'),
        ('confirmed', 'Confirmed by Vendor'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('fleet_added', 'Added to Fleet'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='ordered', required=True, tracking=True)

    # Financial
    purchase_price = fields.Float(
        string='Purchase Price',
        help='Price paid to vendor'
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )

    # Delivery Information
    expected_delivery_date = fields.Date(string='Expected Delivery')
    actual_delivery_date = fields.Date(string='Actual Delivery Date')
    delivery_location = fields.Char(string='Delivery Location')

    # Fleet Integration
    fleet_vehicle_id = fields.Many2one(
        'fleet.vehicle',
        string='Fleet Vehicle',
        help='Vehicle created from this order'
    )
    is_added_to_fleet = fields.Boolean(
        string='Added to Fleet',
        compute='_compute_is_added_to_fleet',
        store=True
    )

    # Additional Info
    notes = fields.Text(string='Notes')
    invoice_number = fields.Char(string='Vendor Invoice Number')
    chassis_number = fields.Char(string='Chassis Number')

    # Import Reference
    import_reference = fields.Char(
        string='Import Reference',
        help='Reference from Excel import'
    )

    @api.depends('fleet_vehicle_id')
    def _compute_is_added_to_fleet(self):
        for order in self:
            order.is_added_to_fleet = bool(order.fleet_vehicle_id)

    def action_confirm_order(self):
        """Confirm order with vendor"""
        self.write({'state': 'confirmed'})

    def action_mark_in_transit(self):
        """Mark order as in transit"""
        self.write({'state': 'in_transit'})

    def action_mark_delivered(self):
        """Mark order as delivered"""
        self.write({
            'state': 'delivered',
            'actual_delivery_date': fields.Date.today()
        })

    def action_create_fleet_vehicle(self):
        """Create fleet vehicle from this order"""
        self.ensure_one()

        if self.fleet_vehicle_id:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'fleet.vehicle',
                'res_id': self.fleet_vehicle_id.id,
                'view_mode': 'form',
                'target': 'current',
            }

        # Create vehicle
        vehicle_vals = {
            'model_id': self._get_or_create_model(self.brand, self.car_type),
            'license_plate': 'PENDING',
            'color': self.color,
            'model_year': self.model_year,
            'purchase_cost': self.purchase_price,
            'purchase_date': self.actual_delivery_date or self.order_date,
            'rental_status': 'available',
            'chassis_number': self.chassis_number or '',
        }

        vehicle = self.env['fleet.vehicle'].create(vehicle_vals)

        self.write({
            'fleet_vehicle_id': vehicle.id,
            'state': 'fleet_added'
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'fleet.vehicle',
            'res_id': vehicle.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _get_or_create_model(self, brand, car_type):
        """Get or create vehicle model"""
        # Try to find existing model
        model_name = f"{brand} {car_type}"
        model = self.env['fleet.vehicle.model'].search([
            ('name', '=', model_name)
        ], limit=1)

        if not model:
            # Get or create brand
            brand_obj = self.env['fleet.vehicle.model.brand'].search([
                ('name', '=', brand)
            ], limit=1)

            if not brand_obj:
                brand_obj = self.env['fleet.vehicle.model.brand'].create({
                    'name': brand
                })

            # Create model
            model = self.env['fleet.vehicle.model'].create({
                'name': car_type,
                'brand_id': brand_obj.id,
            })

        return model.id

    def action_cancel(self):
        """Cancel order"""
        self.write({'state': 'cancelled'})

    def name_get(self):
        """Display name"""
        result = []
        for record in self:
            name = f"{record.system_order_number} - {record.brand} {record.car_type}"
            result.append((record.id, name))
        return result