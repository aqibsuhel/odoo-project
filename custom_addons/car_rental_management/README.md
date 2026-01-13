# Car Rental Management Module for Odoo 19

A comprehensive car rental management system for Odoo 19 with complete fleet management, booking system, contracts, maintenance tracking, and financial integration.

## Features

### 1. Fleet/Vehicle Management
- Complete vehicle database with all specifications
- Vehicle status tracking (Available, Reserved, Rented, Maintenance, Accident, Inactive)
- Vehicle categorization (Economy, Sedan, SUV, Luxury, etc.)
- Mileage tracking and monitoring
- Vehicle utilization statistics

### 2. Customer Management
- Individual and corporate customer support
- Driving license tracking with expiry alerts
- Identification document management (National ID, Iqama, Passport)
- Blacklist management
- Customer rating system
- Rental history and statistics

### 3. Reservation & Booking System
- Date/time-based bookings
- Vehicle availability checking
- Automatic pricing calculation
- Add-on services (GPS, Child Seat, WiFi, etc.)
- Optional driver assignment
- Multiple insurance types

### 4. Rental Contract Management
- Legal contract generation
- Vehicle handover and return process
- Initial and return condition documentation
- Photo attachment capability
- Damage and late fee tracking
- Automatic invoice generation

### 5. Pricing & Tariff Management
- Dynamic pricing by category
- Daily, weekly, and monthly rates
- Corporate discounts
- Seasonal pricing rules
- Long-term rental discounts

### 6. Invoicing & Accounting
- Automatic invoice creation
- Late return charges
- Damage fees
- Fuel charges
- VAT/Tax support
- Full integration with Odoo Accounting

### 7. Maintenance & Service Management
- Scheduled maintenance tracking
- Mileage-based service alerts
- Service history
- Workshop/vendor management
- Cost tracking

### 8. Insurance & Accident Management
- Insurance policy tracking
- Expiry date alerts
- Accident reporting
- Insurance claim management
- Repair cost tracking

### 9. Driver Management
- Driver database with license tracking
- Availability management
- Payment tracking (Monthly/Per Trip/Hourly)
- Performance statistics

### 10. Security & Access Control
- Role-based access (Officer, Manager, Admin)
- Activity logging
- Approval workflows

## Installation

### Prerequisites
- Odoo 19 installed
- Python 3.10+
- Required Odoo modules: fleet, sale_management, account, crm, stock, maintenance, contacts, hr

### Steps

1. **Copy the module to Odoo addons directory:**
   ```bash
   cp -r car_rental_management /path/to/odoo/addons/
   ```

2. **Set proper permissions:**
   ```bash
   chmod -R 755 /path/to/odoo/addons/car_rental_management
   ```

3. **Update Apps List in Odoo:**
   - Go to Apps menu
   - Click "Update Apps List"
   - Search for "Car Rental Management"

4. **Install the module:**
   - Click "Install" on the Car Rental Management module
   - Wait for installation to complete

## Configuration

### Initial Setup

1. **Create Vehicle Categories:**
   - Go to: Car Rental > Configuration > Vehicle Categories
   - The module comes with default categories (Economy, Sedan, SUV, Luxury)
   - Customize or add new categories as needed

2. **Set up Add-on Services:**
   - Go to: Car Rental > Configuration > Add-ons
   - Create add-ons like GPS, Child Seat, WiFi, etc.

3. **Add Vehicles:**
   - Go to: Car Rental > Fleet > Vehicles
   - Add your fleet vehicles with all details
   - Assign categories to each vehicle

4. **Configure Pricing Rules:**
   - Go to: Car Rental > Configuration > Pricing Rules
   - Set up seasonal or promotional pricing if needed

5. **Add Drivers (if applicable):**
   - Go to: Car Rental > Drivers
   - Add driver information with license details

6. **Set up Insurance Policies:**
   - Go to: Car Rental > Maintenance > Insurance
   - Add insurance policies for your vehicles

## Usage Workflow

### Creating a Rental Booking

1. **Navigate to:** Car Rental > Rental > Bookings
2. Click **Create**
3. Fill in:
   - Customer (create if new)
   - Vehicle
   - Pickup and return dates/times
   - Location details
   - Insurance type
   - Add-ons
4. Click **Confirm**

### Converting Booking to Contract

1. Open confirmed booking
2. Click **Create Contract**
3. System generates rental contract
4. Review and confirm contract

### Vehicle Handover

1. Open confirmed contract
2. Click **Start Rental (Handover)**
3. Fill in handover wizard:
   - Current mileage
   - Fuel level
   - Vehicle condition
   - Upload photos
4. Click **Confirm Handover**
5. Vehicle status changes to "Rented"

### Vehicle Return

1. Open ongoing contract
2. Click **Return Vehicle**
3. Fill in return wizard:
   - Return mileage
   - Fuel level
   - Condition notes
   - Any damages or extra charges
4. System calculates late fees if applicable
5. Customer accepts charges
6. Click **Confirm Return**
7. Invoice is automatically generated

### Managing Maintenance

1. **Navigate to:** Car Rental > Maintenance > Maintenance
2. Create maintenance record for scheduled service
3. Maintenance blocks vehicle from booking
4. Mark as complete when done
5. Vehicle returns to available status

### Handling Accidents

1. **Navigate to:** Car Rental > Maintenance > Accidents
2. Create accident record
3. Vehicle status changes to "Accident"
4. File insurance claim if needed
5. Track repair status
6. Mark as complete or write-off

## Reports & Analytics

Access reports via: Car Rental > Reports

Available reports:
- Vehicle utilization
- Revenue by vehicle
- Customer statistics
- Maintenance costs
- Late returns
- Top performing vehicles

## Security Groups

### Rental Officer
- Create and manage bookings
- View contracts
- Basic customer management

### Rental Manager
- All Officer permissions
- Create and modify contracts
- Manage pricing
- Access reports
- Manage maintenance

### Rental Administrator
- Full system access
- Configure categories and add-ons
- Manage security settings
- Delete records

## Customization

### Adding Custom Vehicle Categories
Edit: `data/vehicle_category_data.xml`

### Modifying Default Rates
Edit category records via UI or data files

### Adding Custom Fields
Extend models in: `models/` directory

### Custom Reports
Add report templates in: `reports/` directory

## Troubleshooting

### Module not appearing in Apps list
- Ensure module is in addons path
- Update apps list
- Check Odoo logs for errors

### Access denied errors
- Verify user has correct security group
- Check ir.model.access.csv

### Vehicles not showing in bookings
- Verify vehicle status is "Available"
- Check vehicle category is set
- Ensure insurance is active

## Support & Development

### Module Structure
```
car_rental_management/
├── __init__.py
├── __manifest__.py
├── models/          # Business logic
├── views/           # UI definitions
├── wizard/          # Wizards for special processes
├── security/        # Access rights
├── data/            # Default data
├── reports/         # Report templates
└── demo/            # Demo data
```

### Key Models
- `fleet.vehicle` - Extended for rental management
- `rental.booking` - Reservation system
- `rental.contract` - Rental agreements
- `rental.vehicle.category` - Vehicle categories
- `res.partner` - Extended for customer info
- `rental.maintenance` - Maintenance tracking
- `rental.insurance` - Insurance management
- `rental.accident` - Accident records
- `rental.driver` - Driver management

## License

LGPL-3

## Author

Your Company

## Version

19.0.1.0.0

## Credits

Built for Odoo 19 Community and Enterprise editions.
