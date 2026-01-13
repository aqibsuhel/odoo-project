# -*- coding: utf-8 -*-
{
    'external_dependencies': {'python':['pandas','openpyxl']},
    'name': 'Car Rental Management',
    'version': '19.0.1.0.0',
    'category': 'Sales/Rental',
    'summary': 'Complete Car Rental Management System',
    'description': """
        Complete Car Rental Management System
        ======================================
        * Fleet/Vehicle Management
        * Customer Management with CRM integration
        * Reservation & Booking System
        * Rental Contract Management
        * Dynamic Pricing & Tariff Management
        * Invoicing & Accounting Integration
        * Maintenance & Service Tracking
        * Insurance & Accident Management
        * Driver Management
        * Advanced Security & Access Control
        * Comprehensive Reports & Dashboard
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'fleet',
        'sale_management',
        'account',
        'crm',
        'stock',
        'maintenance',
        'contacts',
        'hr',
        'mail'
    ],

    'data': [
        # Security
        #'security/car_rental_security.xml',
        'security/ir.model.access.csv',
        
        # Data
        'data/sequence_data.xml',
        'data/vehicle_category_data.xml',
        'data/mail_template_data.xml',
        
        # Views - Fleet
        'views/fleet_vehicle_views.xml',
        'views/vehicle_category_views.xml',
        
        # Views - Customer
        'views/res_partner_views.xml',
        
        # Views - Rental
        'views/rental_booking_views.xml',
        'views/rental_contract_views.xml',
        'views/rental_pricing_views.xml',
        
        # Views - Maintenance
        'views/rental_maintenance_views.xml',
        'views/rental_insurance_views.xml',
        'views/rental_accident_views.xml',
        
        # Views - Driver
        'views/rental_driver_views.xml',
        
        # Views - Other
        'views/rental_addon_views.xml',
        
        # Wizards
        'wizard/rental_handover_wizard_views.xml',
        'wizard/rental_return_wizard_views.xml',
        
        # Reports
        'reports/rental_reports.xml',
        'reports/rental_contract_report_template.xml',
        'reports/rental_invoice_report_template.xml',
        
        # Menus
        'views/menus.xml',
        #vendor management
        'views/vendor_order_views.xml',
        #'views/vendor_views_extended.xml',
        'views/vendor_menus.xml',
    ],
    'demo': [
        'demo/demo_data.xml',
    ],
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,
    'auto_install': False,

}
