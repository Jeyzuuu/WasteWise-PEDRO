from flask import Flask, render_template, jsonify, request
import csv
import os
import serial
import time
# import fcntl

app = Flask(__name__)

# Set the absolute path for the CSV file to avoid permission issues
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, 'students.csv')
WASTE_CSV_FILE = os.path.join(BASE_DIR, 'waste_types.csv')

# Ensure CSV file exists with the correct header
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['LRN', 'Name', 'Credit Points'])

#def safe_open_csv(path, mode):
 #   file = open(path, mode)
  #  fcntl.flock(file, fcntl.LOCK_EX)  # Lock the file
   # return file

# Example usage when reading CSV
#with safe_open_csv(CSV_FILE, 'r') as file:
  #  reader = csv.DictReader(file)
    # Read the file here

def get_student_from_csv(lrn):
    print(f"Fetching student with LRN: {lrn}")  # Debugging to see if LRN is null
    if not lrn:
        return None  # If LRN is null, immediately return None

    with open(CSV_FILE, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row['LRN'].strip() == lrn:
                return row
    return None

# Route for the root URL
@app.route('/')
def index():
    return render_template('index.html')

# Registration endpoint
@app.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        lrn = data['lrn'].strip()
        name = data['name'].strip()

        # Check if the LRN already exists in the CSV
        student = get_student_from_csv(lrn)
        if student:
            return jsonify({"success": False, "message": "LRN already registered"}), 400

        # Save the student data to CSV
        with open(CSV_FILE, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([lrn, name, 0])  # Initialize credit points to 0

        return jsonify({"success": True, "message": "Registered successfully"}), 200
    except Exception as e:
        print(f"Error in registration: {e}")
        return jsonify({"success": False, "message": "Registration failed"}), 500


@app.route('/leaderboard')
def leaderboard():
    try:
        students = []
        with open(CSV_FILE, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                print(f"Reading row: {row}")  # Debugging each row
                students.append(row)  # Add each student to the list

        # Sort the students by credit points (convert to float for correct sorting)
        sorted_students = sorted(students, key=lambda row: float(row['Credit Points']), reverse=True)

        # Limit the leaderboard to top 10 students
        top_students = sorted_students[:10]

        # Debugging: Print the top students to console
        print(f"Top students: {top_students}")

        return jsonify(top_students)
    except Exception as e:
        print(f"Error in leaderboard: {e}")
        return jsonify({"error": "Failed to load leaderboard"}), 500


# Route to get student data by LRN (for login via QR/RFID scan)
@app.route('/get_student')
def get_student():
    try:
        lrn = request.args.get('LRN').strip()
        print(f"Fetching student with LRN: {lrn}")  # Debugging
        student = get_student_from_csv(lrn)
        if student:
            print(f"Student found: {student}")  # Debugging
            return jsonify({
                "Name": student['Name'],
                "Credit Points": student['Credit Points']
            })
        else:
            print(f"Student not found: {lrn}")  # Debugging
            return jsonify({"error": "Student not found"}), 404
    except Exception as e:
        print(f"Error in get_student: {e}")
        return jsonify({"error": "An error occurred"}), 500


# Helper function to retrieve waste type from CSV using barcode
def get_waste_type_from_csv(barcode):
    try:
        with open(WASTE_CSV_FILE, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['Barcode'].strip() == barcode:
                    return row
    except FileNotFoundError:
        print("Waste CSV file not found.")
    except Exception as e:
        print(f"Error in get_waste_type_from_csv: {e}")
    return None

# Route to handle waste barcode scanning
@app.route('/scan_waste', methods=['GET'])
def scan_waste():
    try:
        barcode = request.args.get('barcode').strip()
        waste = get_waste_type_from_csv(barcode)
        
        if waste:
            return jsonify({
                "Name": waste['Name'],
                "Category": waste['Category']  # Biodegradable or Recyclable
            }), 200
        else:
            return jsonify({"error": "Waste type not found"}), 404
    except Exception as e:
        print(f"Error in scan_waste: {e}")
        return jsonify({"error": "An error occurred while scanning waste"}), 500

# Route to register a new waste type
@app.route('/register_waste', methods=['POST'])
def register_waste():
    try:
        data = request.get_json()
        barcode = data['barcode'].strip()
        name = data['name'].strip()
        category = data['category'].strip()

        # Check if the waste type already exists in the CSV
        waste = get_waste_type_from_csv(barcode)
        if waste:
            return jsonify({"success": False, "message": "Waste type already exists"}), 400

        # Add the new waste type to the CSV
        with open(WASTE_CSV_FILE, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([barcode, name, category])

        return jsonify({"success": True, "message": "Waste type registered successfully"}), 200
    except Exception as e:
        print(f"Error in registering waste: {e}")
        return jsonify({"success": False, "message": "Failed to register waste"}), 500

@app.route('/redeem', methods=['POST'])
def redeem_item():
    try:
        data = request.get_json()
        lrn = data['LRN']
        item_name = data['item_name']

        # Define redeemable items and their required points
        redeemableItems = [
            { 'name': 'Notebook', 'pointsRequired': 10 },
            { 'name': 'Pen', 'pointsRequired': 5 },
            { 'name': 'Eraser', 'pointsRequired': 2 }
        ]

        # Find the item
        item = next((i for i in redeemableItems if i['name'] == item_name), None)
        if not item:
            return jsonify({"error": "Invalid item selected."}), 400

        # Get student from CSV
        student = get_student_from_csv(lrn)
        if not student:
            return jsonify({"error": "Student not found."}), 404

        current_points = float(student['Credit Points'])

        # Check and deduct points
        if current_points < item['pointsRequired']:
            return jsonify({"error": "Not enough credit points."}), 400

        # Deduct the points and update CSV
        new_points = current_points - item['pointsRequired']
        update_student_credits(lrn, new_points)  # Update the CSV correctly
        
        return jsonify({"success": True, "remaining_points": new_points})
    except Exception as e:
        print(f"Error in redeem_item: {e}")
        return jsonify({"error": "Redemption failed."}), 500


# arduino = serial.Serial('/dev/ttyUSB0', 9600, timeout=0.5)  # Adjust port as needed

# Route to log waste
@app.route('/log_waste', methods=['POST'])
def log_waste():
    try:
        data = request.get_json()
        lrn = data['LRN'].strip()
        waste_type = data['waste_type']
        quantity = int(data['quantity'])  # Ensure quantity is an integer

        # Get student data
        student = get_student_from_csv(lrn)
        if not student:
            return jsonify({'error': 'Student not found.'}), 404

        try:
            # Send command to Arduino based on waste type
            if waste_type == 'Biodegradable':
                arduino.write("waste_biodegradable\n".encode())
            elif waste_type == 'Recyclable':
                arduino.write("waste_recyclable\n".encode())
            else:
                return jsonify({'error': 'Invalid waste type.'}), 400

            # Read response from Arduino
            response = arduino.read_until().decode().strip()
            if response == "No waste detected! Place the waste first.":
                return jsonify({"error": "No waste detected! Place the waste first."}), 400
            elif response == "Waste detected":
                # Add credit points if waste was detected
                credits_earned = calculate_credits(waste_type, quantity)
                current_points = float(student['Credit Points'])
                new_points = current_points + credits_earned
                update_student_credits(lrn, new_points)

                return jsonify({
                    "credits_earned": credits_earned,
                    "new_credit_points": round(new_points, 1)
                })
        except Exception as e:
            print(f"Error sending to Arduino: {e}")
            return jsonify({"error": "Failed to communicate with Arduino"}), 500

    except Exception as e:
        print(f"Error in log_waste: {e}")
        return jsonify({"error": "A problem occurred while logging waste."}), 500@app.route('/log_waste', methods=['POST'])
def log_waste():
    try:
        data = request.get_json()

        # Check if LRN or waste_type is None
        lrn = data.get('LRN')
        waste_type = data.get('waste_type')
        quantity = data.get('quantity', 1)  # Default to 1 if not provided

        if not lrn:
            return jsonify({"error": "LRN is missing."}), 400
        if not waste_type:
            return jsonify({"error": "Waste type is missing."}), 400

        lrn = lrn.strip()
        waste_type = waste_type.strip()
        quantity = int(quantity)

        # Get student data
        student = get_student_from_csv(lrn)
        if not student:
            return jsonify({'error': 'Student not found.'}), 404

        # Send command to Arduino based on waste type
        try:
            if waste_type == 'Biodegradable':
                arduino.write("waste_biodegradable\n".encode())
            elif waste_type == 'Recyclable':
                arduino.write("waste_recyclable\n".encode())
            else:
                return jsonify({'error': 'Invalid waste type.'}), 400

            # Read response from Arduino
            response = arduino.read_until().decode().strip()
            if response == "No waste detected! Place the waste first.":
                return jsonify({"error": "No waste detected! Place the waste first."}), 400
            elif response == "Waste detected":
                # Add credit points if waste was detected
                credits_earned = calculate_credits(waste_type, quantity)
                current_points = float(student['Credit Points'])
                new_points = current_points + credits_earned
                update_student_credits(lrn, new_points)

                return jsonify({
                    "credits_earned": credits_earned,
                    "new_credit_points": round(new_points, 1)
                })

        except Exception as e:
            print(f"Error sending to Arduino: {e}")
            return jsonify({"error": "Failed to communicate with Arduino"}), 500

    except Exception as e:
        print(f"Error in log_waste: {e}")
        return jsonify({"error": "A problem occurred while logging waste."}), 500

    # Always ensure a return statement at the end in case something was missed
    return jsonify({"error": "Unexpected behavior occurred in logging waste."}), 500



# Helper function to retrieve student from CSV
def get_student_from_csv(lrn):
    try:
        print(f"Reading CSV for LRN: {lrn}")  # Debugging
        with open(CSV_FILE, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row['LRN'].strip() == lrn:  # Remove leading/trailing spaces
                    print(f"Match found: {row}")  # Debugging
                    return row
    except FileNotFoundError:
        print("CSV file not found.")
    except Exception as e:
        print(f"Error in get_student_from_csv: {e}")
    return None

# Helper function to update student credits
def update_student_credits(lrn, new_points):
    temp_file = os.path.join(BASE_DIR, 'students_temp.csv')
    try:
        # Read all rows from the original CSV
        with open(CSV_FILE, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            rows = list(reader)  # Store all rows

        # Modify the relevant student's row
        with open(temp_file, mode='w', newline='', encoding='utf-8') as file:
            fieldnames = ['LRN', 'Name', 'Credit Points']
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for row in rows:
                if row['LRN'].strip() == lrn:
                    row['Credit Points'] = str(new_points)  # Update to new points
                writer.writerow(row)

        # Replace the old CSV with the updated one
        os.replace(temp_file, CSV_FILE)

    except Exception as e:
        print(f"Error updating student credits: {e}")


# Helper function to calculate credit points
def calculate_credits(waste_type, quantity):
    rates = {
        'Biodegradable': 0,
        'Recyclable': 0.1
    }
    return rates.get(waste_type, 0) * quantity

# Run the Flask app
if __name__ == '__main__':
    app.run(debug=True)
