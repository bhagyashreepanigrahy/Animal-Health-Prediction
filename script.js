const loginBtn = document.getElementById("loginBtn");
const signupBtn = document.getElementById("signupBtn");
const loginModal = document.getElementById("loginModal");
const signupModal = document.getElementById("signupModal");
const openSignup = document.getElementById("openSignup");
const openLogin = document.getElementById("openLogin");
const predictBtn = document.getElementById("predict-btn");
const predictionFormSection = document.getElementById("prediction-form-section");
const cancelPredictionBtn = document.getElementById("cancel-prediction");
const profileNavItem = document.getElementById("profileNavItem");
const profileBtn = document.getElementById("profileBtn");
const profileModal = document.getElementById("profileModal");
const viewHistoryBtn = document.getElementById("viewHistoryBtn");
const historyModal = document.getElementById("historyModal");
const historyCards = document.getElementById("historyCards");
let userEmail = null;
let userName = null;

// Track login status
let isLoggedIn = false;

// --- Open and Close Modals ---
// Login button is now handled dynamically by updateLoginButton()
signupBtn.addEventListener("click", () => openModal(signupModal));

openSignup.addEventListener("click", (e) => {
  e.preventDefault();
  closeModal(loginModal);
  openModal(signupModal);
});

openLogin.addEventListener("click", (e) => {
  e.preventDefault();
  closeModal(signupModal);
  openModal(loginModal);
});

document.querySelectorAll(".close").forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = document.getElementById(btn.dataset.close);
    closeModal(target);
  });
});

function openModal(modal) {
  modal.style.display = "flex";
}
function closeModal(modal) {
  modal.style.display = "none";
}

// Close modal when clicking outside of it
window.addEventListener("click", (e) => {
  if (e.target.classList.contains("modal")) {
    e.target.style.display = "none";
  }
});

// --- LOGIN FORM ---
document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const identifier = e.target[0].value;
  const password = e.target[1].value;
  
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ identifier, password })
    });
    
    const data = await response.json();
    
    if (data.success) {
      alert("Logged in successfully!");
      isLoggedIn = true;
      userName = data.username || null;
      updateLoginButton();
      closeModal(loginModal);
      e.target.reset();
    } else {
      alert(data.message || "Login failed. Please try again.");
    }
  } catch (error) {
    console.error('Login error:', error);
    alert("An error occurred. Please try again.");
  }
});

// Function to update login button text based on login status
function updateLoginButton() {
  const loginBtn = document.getElementById("loginBtn");
  if (isLoggedIn) {
    loginBtn.textContent = "Logout";
    loginBtn.onclick = logout;
    if (profileNavItem) profileNavItem.style.display = "inline-block";
  } else {
    loginBtn.textContent = "Log In";
    loginBtn.onclick = () => openModal(loginModal);
    if (profileNavItem) profileNavItem.style.display = "none";
  }
}

// Logout function
async function logout() {
  try {
    const response = await fetch('/api/logout', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    });
    
    const data = await response.json();
    if (data.success) {
      isLoggedIn = false;
      alert("Logged out successfully!");
      updateLoginButton();
      predictionFormSection.style.display = "none";
    }
  } catch (error) {
    console.error('Logout error:', error);
    // Still logout locally even if API call fails
    isLoggedIn = false;
    updateLoginButton();
    predictionFormSection.style.display = "none";
  }
}

// Initialize login button on page load
updateLoginButton();

// Check session on page load
async function checkSession() {
  try {
    const response = await fetch('/api/check-session');
    const data = await response.json();
    if (data.logged_in) {
      isLoggedIn = true;
      userEmail = data.email || null;
      userName = data.username || null;
      updateLoginButton();
    }
  } catch (error) {
    console.error('Session check error:', error);
  }
}

// Check session when page loads
checkSession();

// --- SIGNUP FORM ---
document.getElementById("signupForm").addEventListener("submit", async (e) => {
  e.preventDefault();

  const username = document.getElementById("signupUsername").value;
  const email = e.target[1].value;
  const pass = document.getElementById("signupPass");
  const confirm = document.getElementById("confirmPass");
  const message = document.getElementById("signupMessage");

  // Reset states
  pass.style.borderColor = "#ccc";
  confirm.style.borderColor = "#ccc";
  message.style.display = "none";

  // Password check
  if (pass.value !== confirm.value) {
    alert("❌ Passwords do not match!");
    pass.style.borderColor = "red";
    confirm.style.borderColor = "red";
    return;
  }

  try {
    const response = await fetch('/api/signup', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ username, email, password: pass.value })
    });
    
    const data = await response.json();
    
    if (data.success) {
      message.textContent = "✅ Thank you for signing up!";
      message.style.display = "block";
      isLoggedIn = true;
      userName = data.username || username;
      updateLoginButton();
      
      setTimeout(() => {
        document.getElementById("signupForm").reset();
        message.style.display = "none";
        closeModal(signupModal);
      }, 2500);
    } else {
      alert(data.message || "Signup failed. Please try again.");
    }
  } catch (error) {
    console.error('Signup error:', error);
    alert("An error occurred. Please try again.");
  }
});

// Profile modal and history interface
if (profileBtn) {
  profileBtn.addEventListener("click", (e) => {
    e.preventDefault();
    if (!isLoggedIn) return;
    openModal(profileModal);
    const nameEl = document.getElementById("profileName");
    const base = userName || (userEmail ? userEmail.split('@')[0] : "User");
    const displayName = base ? base.charAt(0).toUpperCase() + base.slice(1) : "User";
    if (nameEl) nameEl.textContent = displayName;
  });
}

if (viewHistoryBtn) {
  viewHistoryBtn.addEventListener("click", async () => {
    openModal(historyModal);
    if (historyCards) historyCards.innerHTML = "Loading...";
    try {
      const resp = await fetch('/api/predictions/history');
      const data = await resp.json();
      if (data.success) {
        const items = data.items || [];
        if (items.length === 0) {
          historyCards.innerHTML = "No predictions yet";
        } else {
          historyCards.innerHTML = items.map(i => {
            const created = i.created_at ? new Date(i.created_at).toLocaleString() : "";
            const metaLeft = [i.animal_type, i.breed, i.gender].filter(Boolean).join(' • ');
            const metaRight = [
              (i.age != null ? `Age ${i.age}` : null),
              (i.weight != null ? `Weight ${i.weight} kg` : null),
              (i.duration != null ? `Duration ${i.duration} days` : null)
            ].filter(Boolean).join(' • ');
            const symptoms = [
              ['Appetite Loss', i.appetite_loss],
              ['Vomiting', i.vomiting],
              ['Diarrhea', i.diarrhea],
              ['Coughing', i.coughing],
              ['Labored Breathing', i.labored_breathing],
              ['Lameness', i.lameness],
              ['Skin Lesions', i.skin_lesions],
              ['Nasal Discharge', i.nasal_discharge],
              ['Eye Discharge', i.eye_discharge]
            ].filter(([,v]) => String(v||'no').toLowerCase() === 'yes');
            const vitals = [
              i.body_temperature ? `Temp ${i.body_temperature}` : null,
              i.heart_rate ? `Heart Rate ${i.heart_rate}` : null
            ].filter(Boolean).join(' • ');
            const symptomsHtml = symptoms.length ? `
              <div class="history-meta" style="margin-top:.5rem;">
                ${symptoms.map(([name]) => `<span style="display:inline-block;background:#f0f9ff;color:#0369a1;border:1px solid #bae6fd;border-radius:999px;padding:4px 10px;font-size:.85rem;margin-right:6px;">${name}</span>`).join('')}
              </div>` : '';
            const vitalsHtml = vitals ? `
              <div class="history-meta" style="margin-top:.5rem;">
                ${vitals}
              </div>` : '';
            return `
              <div class="history-item" style="border:1px solid #eee; border-radius:12px; padding:14px; margin-bottom:12px; box-shadow: 0 2px 6px rgba(0,0,0,0.06);">
                <div class="history-title" style="font-weight:600; font-size:1.1rem;">${i.predicted_disease || 'Unknown'}</div>
                <div class="history-meta" style="display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap;">
                  <span>${metaLeft}</span>
                  <span>${metaRight}${created ? ` • ${created}` : ''}</span>
                </div>
                ${symptomsHtml}
                ${vitalsHtml}
              </div>
            `;
          }).join('');
        }
      } else {
        historyCards.innerHTML = data.message || "Failed to load history";
      }
    } catch (err) {
      historyCards.innerHTML = "Error loading history";
    }
  });
}

// --- PREDICTION FORM FUNCTIONALITY ---
const thankYouSection = document.getElementById("thank-you-section");
const predictDiseaseBtn = document.getElementById("predict-disease-btn");

// Show prediction form when button is clicked (only if logged in)
predictBtn.addEventListener("click", () => {
  if (isLoggedIn) {
    // User is logged in, show the prediction form
    predictionFormSection.style.display = "block";
    window.scrollTo({
      top: predictionFormSection.offsetTop,
      behavior: "smooth"
    });
  } else {
    // User not logged in, show login modal
    alert("Please log in to make predictions.");
    openModal(loginModal);
  }
});

// Hide prediction form when cancel button is clicked
cancelPredictionBtn.addEventListener("click", () => {
  predictionFormSection.style.display = "none";
  document.getElementById("predictionForm").reset();
});

// This duplicate event listener is removed - handled above

// Handle predict disease button click (if exists)
if (predictDiseaseBtn) {
  predictDiseaseBtn.addEventListener("click", () => {
    // Show form again for new prediction
    document.getElementById("thank-you-message").style.display = "none";
    document.getElementById("prediction-form-inputs").style.display = "block";
    document.getElementById("predictionForm").reset();
  });
}

// Event listener for new prediction button
document.getElementById("new-prediction-btn").addEventListener("click", function() {
  // Reset form and show input fields
  document.getElementById("thank-you-message").style.display = "none";
  document.getElementById("prediction-form-inputs").style.display = "block";
  document.getElementById("predictionForm").reset();
});

// Animal breed data
const breedData = {
  cat: ['Siamese', 'Persian', 'Maine Coon', 'Bengal', 'Ragdoll', 
        'British Shorthair', 'Russian Blue', 'Sphynx', 'Abyssinian', 
        'Devon Rex', 'Scottish Fold', 'Siberian', 'American Curl', 'Manx', 
        'Bombay', 'Burmese'],
  dog: ['Labrador', 'Beagle', 'German Shepherd', 'Bulldog', 'Poodle', 
        'Chihuahua', 'Siberian Husky', 'Golden Retriever', 'Dachshund', 
        'Husky', 'Border Collie', 'Labrador Retriever', 'Rottweiler', 
        'Shih Tzu', 'Dalmatian', 'Akita', 'Boxer', 'Corgi', 
        'Doberman Pinscher', 'Pit Bull', 'Cocker Spaniel', 
        'Yorkshire Terrier'],
  cow: ['Holstein', 'Jersey', 'Hereford', 'Angus', 'Brahman', 'Limousin', 
        'Red Angus', 'Guernsey', 'Simmental', 'Shorthorn', 'Brown Swiss', 
        'Charolais', 'Aberdeen Angus', 'Ayrshire', 'Dexter', 'Red Poll', 
        'Belted Galloway'],
  horse: ['Thoroughbred', 'Arabian', 'Clydesdale', 'Quarter Horse', 
        'Appaloosa', 'Morgan', 'Standardbred', 'Shire', 'American Quarter', 
        'Percheron', 'Tennessee Walker', 'Welsh Pony', 'Paint', 'Belgian', 
        'Shetland Pony', 'Pinto', 'Mustang', 'Tennessee Walking Horse', 
        'Andalusian'],
  rabbit: ['Holland Lop', 'Mini Rex', 'Flemish Giant', 'English Angora', 
        'Himalayan', 'Dutch', 'Mini Lop', 'English Spot', 'English Lop'],
  sheep: ['Merino', 'Suffolk', 'Dorper', 'Cheviot', 'Romney', 'Lincoln', 
        'Texel', 'Border Leicester', 'Finnsheep', 'Leicester Longwool', 
        'Dorset', 'Karakul', 'Corriedale', 'Southdown', 'Tunis', 
        'Blackface', 'Rambouillet', 'Hampshire'],
  goat: ['Boer', 'Alpine', 'Nubian', 'Toggenburg', 'Kiko', 'LaMancha', 
        'Saanen', 'Nigerian Dwarf', 'Angora'],
  pig: ['Yorkshire', 'Duroc', 'Berkshire', 'Tamworth', 'Poland China', 
        'Landrace', 'Wessex Saddleback', 'Large White', 'Hampshire', 'Pietrain', 'Chester White']
};

// Update breed dropdown based on animal type selection
const animalTypeSelect = document.getElementById("animalType");
const breedSelect = document.getElementById("breed");

animalTypeSelect.addEventListener("change", () => {
  const selectedAnimal = animalTypeSelect.value;
  
  // Clear current options
  breedSelect.innerHTML = "";
  
  if (selectedAnimal && breedData[selectedAnimal]) {
    // Enable the breed dropdown
    breedSelect.disabled = false;
    
    // Add default option
    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.disabled = true;
    defaultOption.selected = true;
    defaultOption.textContent = `Select ${selectedAnimal.charAt(0).toUpperCase() + selectedAnimal.slice(1)} Breed`;
    breedSelect.appendChild(defaultOption);
    
    // Add breed options
    breedData[selectedAnimal].forEach(breed => {
      const option = document.createElement("option");
      option.value = breed.toLowerCase().replace(/\s+/g, '_');
      option.textContent = breed;
      breedSelect.appendChild(option);
    });
  } else {
    // Disable the breed dropdown if no animal type is selected
    breedSelect.disabled = true;
    
    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.disabled = true;
    defaultOption.selected = true;
    defaultOption.textContent = "Select Animal Type First";
    breedSelect.appendChild(defaultOption);
  }
});

// Handle form submission
document.getElementById("predictionForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  
  if (!isLoggedIn) {
    alert("Please log in to make predictions.");
    openModal(loginModal);
    return;
  }
  
  // Collect form data
  const formData = {
    animalType: document.getElementById("animalType").value,
    breed: document.getElementById("breed").value,
    gender: document.getElementById("gender").value,
    age: document.getElementById("age").value,
    weight: document.getElementById("weight").value,
    duration: document.getElementById("duration").value,
    appetiteLoss: document.getElementById("appetiteLoss").value,
    vomiting: document.getElementById("vomiting").value,
    diarrhea: document.getElementById("diarrhea").value,
    coughing: document.getElementById("coughing").value,
    laboredBreathing: document.getElementById("laboredBreathing").value,
    lameness: document.getElementById("lameness").value,
    skinLesions: document.getElementById("skinLesions").value,
    nasalDischarge: document.getElementById("nasalDischarge").value,
    eyeDischarge: document.getElementById("eyeDischarge").value,
    bodyTemperature: document.getElementById("bodyTemperature").value,
    heartRate: document.getElementById("heartRate").value
  };
  
  // Show loading state
  const submitBtn = e.target.querySelector('button[type="submit"]');
  const originalText = submitBtn.textContent;
  submitBtn.disabled = true;
  submitBtn.textContent = "Predicting...";
  
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(formData)
    });
    
    const data = await response.json();
    
    if (data.success) {
      // Show prediction result
      document.getElementById("prediction-form-inputs").style.display = "none";
      document.getElementById("thank-you-message").style.display = "block";
      
      // Update prediction result display
      const predictionText = document.getElementById("prediction-text");
      if (data.prediction) {
        predictionText.innerHTML = 
          `<div class="prediction-box">` +
          `<h3>🔬 Predicted Disease</h3>` +
          `<div class="prediction-disease">${data.prediction}</div>` +
          `<p class="prediction-info">✓ Your prediction has been saved to your account</p>` +
          `</div>`;
      } else {
        predictionText.innerHTML = 
          `<div class="prediction-box" style="border-color: #ff6b6b;">` +
          `<p style="color: #ff6b6b; font-size: 1.2rem;">Unable to make prediction. Please try again.</p>` +
          `</div>`;
      }
      
      // Scroll to result
      window.scrollTo({
        top: document.getElementById("thank-you-message").offsetTop - 100,
        behavior: "smooth"
      });
    } else {
      alert(data.message || "Prediction failed. Please try again.");
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  } catch (error) {
    console.error('Prediction error:', error);
    alert("An error occurred during prediction. Please try again.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = originalText;
  }
});
document.getElementById("contactForm").addEventListener("submit", async function(e){
  e.preventDefault();
  const messageBox = document.getElementById("contactMessage");
  const formData = {
    name: e.target[0].value,
    email: e.target[1].value,
    phone: e.target[2].value || '',
    message: e.target[3].value
  };
  
  // Show loading state
  const submitBtn = e.target.querySelector('button[type="submit"]');
  const originalText = submitBtn.textContent;
  submitBtn.disabled = true;
  submitBtn.textContent = "Sending...";
  messageBox.style.display = "none";
  
  try {
    const response = await fetch('/api/contact', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(formData)
    });
    
    const data = await response.json();
    
    if (data.success) {
      messageBox.textContent = "✅ " + data.message;
      messageBox.style.display = "block";
      messageBox.style.color = "#00d8a5";
      
      // Clear form after delay
      setTimeout(() => {
        this.reset();
        messageBox.style.display = "none";
      }, 3000);
    } else {
      messageBox.textContent = "❌ " + (data.message || "Failed to send message. Please try again.");
      messageBox.style.display = "block";
      messageBox.style.color = "#ff6b6b";
    }
  } catch (error) {
    console.error('Contact form error:', error);
    messageBox.textContent = "❌ An error occurred. Please try again.";
    messageBox.style.display = "block";
    messageBox.style.color = "#ff6b6b";
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = originalText;
  }
});
