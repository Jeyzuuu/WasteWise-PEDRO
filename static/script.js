document.addEventListener('DOMContentLoaded', function() {
    console.log("DOM fully loaded"); // Debugging to ensure DOM is loaded

    // Variables to track user state
    let loggedIn = false;
    let lrn = null; // Placeholder for LRN
    let studentName = ""; // Placeholder for student name
    let creditPoints = 0; // Placeholder for credit points

    if (!lrn) {
        console.error("LRN is null or undefined. Please log in properly.");
    } else {
        // Proceed with sending the LRN
        retryFetch('/log_waste', { /* options */ });
    }


    // Get references to buttons and inputs
    const logoutBtn = document.getElementById('logoutBtn');
    const logWasteBtn = document.getElementById('logWasteBtn');
    const scanWasteBtn = document.getElementById('scanWasteBtn');
    const infoBtn = document.querySelector('.info-btn');
    const closeModalBtn = document.querySelector('.close');
    const registerBtn = document.getElementById('registerBtn');

let inactivityTimeout;

// Function to log out the user
function autoLogout() {
    console.log("User inactive, logging out...");
    // Call your existing logout functionality
    logoutBtn.click();
}

// Reset the inactivity timer
function resetInactivityTimer() {
    clearTimeout(inactivityTimeout);
    inactivityTimeout = setTimeout(autoLogout, 10000);  // 10 seconds
}

// Listen for user activity
document.addEventListener('mousemove', resetInactivityTimer);
document.addEventListener('keydown', resetInactivityTimer);
document.addEventListener('click', resetInactivityTimer);

// Start the inactivity timer on page load
resetInactivityTimer();


    // Register functionality
    registerBtn.addEventListener('click', function() {
        console.log("Register button clicked"); // Debugging
        const lrnInput = document.getElementById('registerLrnInput').value;
        const nameInput = document.getElementById('registerNameInput').value;

        if (lrnInput && nameInput) {
            fetch('/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    lrn: lrnInput,
                    name: nameInput
                })
            })
            .then(response => response.json())
            .then(data => {
                console.log("Registration response:", data); // Debugging
                if (data.success) {
                    alert('Registration successful');
                } else {
                    alert(data.message);
                }
            })
            .catch(error => {
                console.error('Error during registration:', error); // Debugging
            });
        } else {
            alert('Please enter both LRN and Name.');
        }
    });

    // Logout functionality: Reset state and update visibility
    logoutBtn.addEventListener('click', function() {
        console.log("Logout button clicked"); // Debugging
        loggedIn = false;
        lrn = null;
        studentName = "";
        creditPoints = 0;

        // Clear student info display
        document.getElementById('mainStudentName').textContent = "Name: ";
        document.getElementById('mainCreditPoints').textContent = "Credit Points: ";

	    // Clear the scanned waste type
        document.getElementById('scannedWasteType').value = "";

        // Hide main content and switch to login/registration screen
        updateVisibility(false);
    });

    // Function to toggle visibility based on login status
    function updateVisibility(showMain) {
        console.log("Updating visibility to showMain:", showMain); // Debugging
        document.getElementById('qrCodeFormContainer').style.display = showMain ? 'none' : 'block';
        document.getElementById('mainContent').style.display = showMain ? 'block' : 'none';
        logoutBtn.style.display = showMain ? 'block' : 'none';
        document.querySelector('.info-btn').style.display = showMain ? 'block' : 'none';
	document.getElementById('faqSection').style.display = showMain ? 'none' : 'block';  // Hide FAQ in main interface
    document.getElementById('redeemSection').style.display = showMain ? 'block' : 'none';  // Show redeem section in main interface

    }

    // Update the leaderboard
    function updateLeaderboard() {
        fetch('/leaderboard')
            .then(response => response.json())
            .then(data => {
                console.log("Leaderboard data fetched:", data);  // Debugging

                const leaderboardTable = document.getElementById('leaderboardTable').getElementsByTagName('tbody')[0];
                leaderboardTable.innerHTML = '';  // Clear any previous entries

                if (Array.isArray(data) && data.length > 0) {
                    data.forEach((student, index) => {
                        const row = leaderboardTable.insertRow();
                        const rankCell = row.insertCell(0);
                        const nameCell = row.insertCell(1);
                        const pointsCell = row.insertCell(2);

                        rankCell.textContent = index + 1;  // Rank
                        nameCell.textContent = student.Name;

                        // Round credit points to 1 decimal place and display
                        let creditPoints = parseFloat(student['Credit Points']).toFixed(1);
                        pointsCell.textContent = creditPoints;
                    });
                } else {
                    leaderboardTable.innerHTML = '<tr><td colspan="3">No data available</td></tr>';  // Handle empty data
                }
            })
            .catch(error => {
                console.error('Error fetching leaderboard:', error);
            });
    }

    // Call this function after the page loads or when the user logs in
    updateLeaderboard();  // Load the leaderboard when the page is ready

    // Auto-trigger QR scan after DOM load
    function autoScanQR() {
        console.log("Auto scan QR triggered"); // Debugging
        document.getElementById('leaderboard').style.display = 'block';
        let simulatedLRN = prompt("Scan your RFID or enter LRN manually");

        if (simulatedLRN) {
            fetch(`/get_student?LRN=${simulatedLRN}`)
                .then(response => response.json())
                .then(data => {
                    console.log("Auto scan QR result:", data); // Debugging
                    if (data.error) {
                        alert('Student not found');
                    } else {
                        loggedIn = true;
                        lrn = simulatedLRN;
                        studentName = data.Name;
                        creditPoints = parseFloat(data["Credit Points"]);

                        // Update student info and round credit points
                        document.getElementById('mainStudentName').textContent = `Welcome, ${studentName}`;
                        updateStudentCreditPoints(creditPoints);

                        // Show the main content and hide the login form
                        updateVisibility(true);
                    }
                })
                .catch(error => {
                    console.error('Error during auto scan:', error); // Debugging
                });
        }
    }

    // Call autoScanQR on page load
    autoScanQR();

    // Handle QR code scanning (simulated)
    scanQRBtn.addEventListener('click', function() {
        console.log("QR code button clicked, refreshing the page..."); // Debugging
        window.location.reload();  // This will refresh the page
    });

    // Update and round credit points
    function updateStudentCreditPoints(points) {
        const roundedPoints = parseFloat(points).toFixed(1);  // Always round to 1 decimal place
        document.getElementById('mainCreditPoints').textContent = `Credit Points: ${roundedPoints}`;
    }

// Redeemable items list
const redeemableItems = [
    { name: "Notebook", pointsRequired: 10 },
    { name: "Pen", pointsRequired: 5 },
    { name: "Eraser", pointsRequired: 2 }
];

// Display redeemable items
function displayRedeemableItems() {
    const redeemContainer = document.getElementById('redeemContainer');
    redeemContainer.innerHTML = '';  // Clear previous content

    redeemableItems.forEach(item => {
        const itemDiv = document.createElement('div');
        itemDiv.innerHTML = `${item.name} - Requires ${item.pointsRequired} points`;
        redeemContainer.appendChild(itemDiv);
    });
}

function redeemItem() {
    const selectedItem = document.getElementById('redeemSelect').value;

    if (selectedItem === "") {
        alert('Please select an item to redeem.');
        return;
    }

    // Confirm the redeem action
    const confirmRedeem = confirm(`Are you sure you want to redeem ${selectedItem}?`);
    if (!confirmRedeem) {
        return;  // If user cancels, stop the process
    }

    // Fetch request to redeem the item
    fetch('/redeem', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            LRN: lrn,
            item_name: selectedItem
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            document.getElementById('redeemMessage').textContent = data.error;
        } else {
            const roundedPoints = parseFloat(data.remaining_points).toFixed(1);
            updateStudentCreditPoints(roundedPoints);
            document.getElementById('redeemMessage').textContent = `You have redeemed: ${selectedItem}. Remaining points: ${roundedPoints}`;
        }
    })
    .catch(error => {
        console.error('Error during redemption:', error);
    });
}


// Event listener for redeem button
document.getElementById('redeemBtn').addEventListener('click', redeemItem);

// Call to display redeemable items when the main interface is loaded
displayRedeemableItems();

    // Fetch student data and call the update function
    fetch(`/get_student?LRN=${lrn}`)
        .then(response => response.json())
        .then(data => {
            if (!data.error) {
                document.getElementById('mainStudentName').textContent = `Welcome, ${data.Name}`;
                updateStudentCreditPoints(data['Credit Points']);
            }
        })
        .catch(error => {
            console.error('Error fetching student data:', error);
        });


// Function to handle barcode scanning
document.getElementById('scanWasteBtn').addEventListener('click', function() {
    const barcode = prompt("Scan or enter waste barcode");

    if (barcode) {
        fetch(`/scan_waste?barcode=${barcode}`)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    // Waste not found, prompt to register new waste
                    if (confirm('Waste not found. Do you want to register this waste?')) {
                        const wasteName = prompt("Enter the name of the waste");
                        const wasteCategory = prompt("Enter the waste category (Biodegradable or Recyclable)");

                        if (wasteName && wasteCategory) {
                            // Send the new waste info to the server
                            fetch('/register_waste', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json'
                                },
                                body: JSON.stringify({
                                    barcode: barcode,
                                    name: wasteName,
                                    category: wasteCategory
                                })
                            })
                            .then(response => response.json())
                            .then(data => {
                                if (data.success) {
                                    alert('Waste registered successfully.');
                                } else {
                                    alert(data.message);
                                }
                            })
                            .catch(error => {
                                console.error('Error during waste registration:', error);
                            });
                        }
                    }
                } else {
                    // Waste recognized, proceed with normal logging
                    document.getElementById('scannedWasteType').value = data.Category;
                    console.log(`Waste scanned: ${data.Name} is ${data.Category}`);
                }
            })
            .catch(error => {
                console.error('Error during waste scanning:', error);
            });
    }
});

  let canLogWaste = true;

    // Log waste without the quantity option (set to 1 by default)
    logWasteBtn.addEventListener('click', function() {
        console.log("Log waste button clicked");
	if (!canLogWaste) {
	    alert('Please wait before logging waste again.');
	    return;
	}
        const wasteType = document.getElementById('scannedWasteType').value;
        const quantity = 1;  // Always use quantity 1 by default

        // Clear the scanned waste type input field
        document.getElementById('scannedWasteType').value = "";

        if (!wasteType) {
            alert('Please provide a valid waste type.');
            return;
        }

        // Fetch call to log waste
        fetch('/log_waste', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ LRN: lrn, waste_type: wasteType, quantity: 1 })  // Send quantity as 1
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                alert(data.error);
            } else {
                // Update and display rounded credit points
                updateStudentCreditPoints(data.new_credit_points);

		canLogWaste = false;
		setTimeout(() => {
		    canLogWaste = true;
		}, 3000);
            }
        })
        .catch(error => {
            console.error('Error during waste logging:', error);
        });
    });

    // Log out functionality
    logoutBtn.addEventListener('click', function() {
        console.log("Logout button clicked"); // Debugging
        loggedIn = false;
        lrn = null;
        studentName = "";
        creditPoints = 0;

        // Hide main content and show QR code screen
        updateVisibility(false);
    });

    // Open and close the about info modal
    infoBtn.addEventListener('click', function() {
        console.log("Info button clicked"); // Debugging
        document.getElementById('aboutModal').style.display = 'block';
        document.body.style.overflow = 'hidden'; // Prevent scrolling
    });

    closeModalBtn.addEventListener('click', function() {
        console.log("Modal close button clicked"); // Debugging
        document.getElementById('aboutModal').style.display = 'none';
        document.body.style.overflow = ''; // Restore scrolling
    });

function retryFetch(url, options, retries = 3) {
    return fetch(url, options).catch(error => {
        if (retries > 0) {
            return retryFetch(url, options, retries - 1);
        } else {
            throw error;
        }
    });
}

// Example usage when logging waste
retryFetch('/log_waste', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ LRN: lrn, waste_type: scannedWasteType, quantity: 1 })
}).then(response => response.json())
  .then(data => console.log(data))
  .catch(error => console.error('Error logging waste:', error));
});
