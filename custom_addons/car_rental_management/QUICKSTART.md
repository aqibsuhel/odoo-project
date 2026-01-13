# Quick Setup Guide - Car Rental Management

## 5-Minute Setup

### Step 1: Install Module (2 minutes)
```bash
# Copy module to Odoo addons
cp -r car_rental_management /path/to/odoo/addons/

# Restart Odoo
sudo service odoo restart

# In Odoo UI:
# Apps > Update Apps List > Search "Car Rental" > Install
```

### Step 2: Basic Configuration (3 minutes)

#### A. Verify Vehicle Categories
1. Go to: **Car Rental > Configuration > Vehicle Categories**
2. Default categories are already created:
   - Economy ($150/day)
   - Sedan ($250/day)
   - SUV ($400/day)
   - Luxury ($600/day)

#### B. Add Your First Vehicle
1. Go to: **Car Rental > Fleet > Vehicles**
2. Click **Create**
3. Fill in:
   - Model Name: e.g., "Toyota Camry 2023"
   - Plate Number: e.g., "ABC-1234"
   - Vehicle Category: Select "Sedan"
   - Fuel Type: Gasoline
   - Current Mileage: 15000
   - Rental Status: Available
4. Save

#### C. Create Sample Customer
1. Go to: **Car Rental > Customers**
2. Click **Create**
3. Fill in:
   - Name: "John Doe"
   - Is Rental Customer: ✓
   - Phone: "555-1234"
   - License Number: "DL123456"
   - License Expiry: Future date
4. Save

### Step 3: Test the System

#### Create Your First Booking
1. **Car Rental > Rental > Bookings** > Create
2. Fill in:
   - Customer: John Doe
   - Vehicle: Toyota Camry 2023
   - Pickup Date: Tomorrow 9:00 AM
   - Return Date: 3 days later 9:00 AM
   - Pickup Location: "Main Office"
   - Drop-off Location: "Main Office"
3. Click **Confirm**

#### Convert to Contract
1. Open the booking
2. Click **Create Contract**
3. Review contract details
4. Click **Confirm**

#### Simulate Handover
1. Open the contract
2. Click **Start Rental (Handover)**
3. Enter:
   - Current Mileage: 15000
   - Fuel Level: Full Tank
   - Condition Notes: "Good condition"
4. Confirm

✅ **You're ready to use the system!**

## Next Steps

1. **Add more vehicles** to your fleet
2. **Set up insurance policies** for vehicles
3. **Create add-on services** (GPS, child seats, etc.)
4. **Add drivers** if you provide driver services
5. **Configure seasonal pricing** rules
6. **Set up maintenance schedules**

## Common Tasks

### Add Insurance for a Vehicle
```
Car Rental > Maintenance > Insurance > Create
- Vehicle: Select vehicle
- Policy Number: Enter policy #
- Insurance Company: Enter name
- Type: Comprehensive
- Start/Expiry dates
- Premium amount
```

### Schedule Maintenance
```
Car Rental > Maintenance > Maintenance > Create
- Vehicle: Select vehicle
- Type: Routine Service
- Scheduled Date: Select date
- Workshop: Enter workshop name
- Estimated Cost: Enter amount
```

### Add Driver
```
Car Rental > Drivers > Create
- Name: Driver name
- License Number: Enter license
- License Expiry: Select date
- Payment Type: Monthly/Per Trip
- Available: ✓
```

### Create Add-on Service
```
Car Rental > Configuration > Add-ons > Create
- Name: "GPS Navigation"
- Code: "GPS"
- Type: GPS Navigation
- Daily Price: 10.00
- Quantity Available: 20
```

## Tips

💡 **Vehicle Status Flow:**
Available → Reserved (on booking) → Rented (on handover) → Available (on return)

💡 **Late Returns:**
System automatically calculates late fees at 150% of daily rate

💡 **Deposit Handling:**
Deposit amount is based on vehicle category, track refund in contract

💡 **Customer Eligibility:**
System checks license validity and blacklist status automatically

💡 **Maintenance Alerts:**
Set next service mileage to get automatic alerts

## Need Help?

1. Check README.md for detailed documentation
2. Review model files in `models/` for business logic
3. Check Odoo logs at `/var/log/odoo/odoo-server.log`
4. Verify security groups if access issues occur

## Security Quick Reference

- **Officer**: Day-to-day operations
- **Manager**: Full operational control + reports
- **Admin**: System configuration + user management

Assign users to groups via: **Settings > Users & Companies > Users**
