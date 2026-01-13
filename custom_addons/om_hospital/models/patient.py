from odoo import api,fields,models

class HospitalPatient(models.Model):
    _name = 'hospital.patient'
    _description = 'Patient Master'

    name = fields.Char(string='Patient Name', required=True)
    DOB = fields.Date(string='DOB')
    gender = fields.Selection([('M','Male'),('F','Female')],string='Gender')

