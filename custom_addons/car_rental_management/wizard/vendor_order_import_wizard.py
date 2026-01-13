# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import io
import pandas as pd
from datetime import datetime


class VendorOrderImport(models.TransientModel):
    _name = 'vendor.order.import.wizard'
    _description = 'Import Vendor Orders from Excel'

    file = fields.Binary(
        string='Excel File',
        required=True,
        help='Upload your vendor orders Excel file'
    )
    filename = fields.Char(string='Filename')

    create_vendors = fields.Boolean(
        string='Auto-create Vendors',
        default=True,
        help='Automatically create vendor contacts if they don\'t exist'
    )

    skip_duplicates = fields.Boolean(
        string='Skip Duplicates',
        default=True,
        help='Skip orders with duplicate system order numbers'
    )

    # Results
    result_message = fields.Html(string='Import Results', readonly=True)

    def action_import(self):
        """Import vendor orders from Excel file"""
        self.ensure_one()

        if not self.file:
            raise UserError('Please upload an Excel file.')

        try:
            # Decode file
            file_data = base64.b64decode(self.file)

            # Read Excel with pandas
            df = pd.read_excel(io.BytesIO(file_data))

            # Skip first row if it's a header row
            if df.iloc[0]['#'] != df.iloc[0]['#']:  # Check if NaN
                df = df[1:].reset_index(drop=True)

            # Process data
            results = self._process_excel_data(df)

            # Update result message
            self.result_message = self._generate_result_message(results)

            # Return action to show results
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'vendor.order.import.wizard',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'new',
                'context': {'show_results': True}
            }

        except Exception as e:
            raise UserError(f'Error importing file: {str(e)}')

    def _process_excel_data(self, df):
        """Process Excel data and create records"""
        results = {
            'total': 0,
            'created': 0,
            'skipped': 0,
            'errors': 0,
            'vendors_created': 0,
            'error_details': []
        }

        VendorOrder = self.env['vendor.order']
        Partner = self.env['res.partner']

        vendor_cache = {}  # Cache for vendor lookups

        for index, row in df.iterrows():
            results['total'] += 1

            try:
                # Skip if essential data missing
                if pd.isna(row['Systems order number']) or pd.isna(row['اسم المورد-']):
                    results['skipped'] += 1
                    continue

                # Get system order number
                system_order_number = str(row['Systems order number']).strip()

                # Check for duplicates
                if self.skip_duplicates:
                    existing = VendorOrder.search([
                        ('system_order_number', '=', system_order_number)
                    ], limit=1)
                    if existing:
                        results['skipped'] += 1
                        continue

                # Get or create vendor
                vendor_name = str(row['اسم المورد-']).strip()

                if vendor_name not in vendor_cache:
                    vendor = Partner.search([
                        ('name', '=', vendor_name),
                        ('is_vendor', '=', True)
                    ], limit=1)

                    if not vendor and self.create_vendors:
                        vendor = Partner.create({
                            'name': vendor_name,
                            'is_vendor': True,
                            'company_type': 'company'
                        })
                        results['vendors_created'] += 1

                    vendor_cache[vendor_name] = vendor.id if vendor else False

                vendor_id = vendor_cache[vendor_name]

                if not vendor_id:
                    results['skipped'] += 1
                    results['error_details'].append(
                        f"Row {index + 2}: Vendor '{vendor_name}' not found"
                    )
                    continue

                # Parse order date
                order_date = row['Order date']
                if pd.isna(order_date):
                    order_date = fields.Date.today()
                elif isinstance(order_date, str):
                    order_date = datetime.strptime(order_date, '%Y-%m-%d').date()

                # Create vendor order
                order_vals = {
                    'system_order_number': system_order_number,
                    'vendor_id': vendor_id,
                    'brand': str(row['ماركة']).strip() if not pd.isna(row['ماركة']) else '',
                    'car_type': str(row['نوع السيارة']).strip() if not pd.isna(row['نوع السيارة']) else '',
                    'color': str(row['لون-']).strip() if not pd.isna(row['لون-']) else '',
                    'model_year': str(row['موديل']).strip() if not pd.isna(row['موديل']) else '',
                    'order_date': order_date,
                    'state': 'ordered',
                    'import_reference': f"Excel Import {fields.Datetime.now()}"
                }

                VendorOrder.create(order_vals)
                results['created'] += 1

            except Exception as e:
                results['errors'] += 1
                results['error_details'].append(
                    f"Row {index + 2}: {str(e)}"
                )

        return results

    def _generate_result_message(self, results):
        """Generate HTML result message"""
        html = f"""
        <div style="padding: 20px;">
            <h3>Import Results</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Total Rows:</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{results['total']}</td>
                </tr>
                <tr style="background-color: #d4edda;">
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Created:</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{results['created']}</td>
                </tr>
                <tr style="background-color: #fff3cd;">
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Skipped:</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{results['skipped']}</td>
                </tr>
                <tr style="background-color: #f8d7da;">
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Errors:</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{results['errors']}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Vendors Created:</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{results['vendors_created']}</td>
                </tr>
            </table>
        """

        if results['error_details']:
            html += """
            <h4 style="margin-top: 20px;">Error Details:</h4>
            <ul>
            """
            for error in results['error_details'][:20]:  # Show first 20 errors
                html += f"<li>{error}</li>"
            html += "</ul>"

        html += "</div>"

        return html

    def action_view_orders(self):
        """View imported orders"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Vendor Orders',
            'res_model': 'vendor.order',
            'view_mode': 'list,form',
            'target': 'current',
        }