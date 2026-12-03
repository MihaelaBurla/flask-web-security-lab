const form = document.querySelector("form");
const password = document.getElementById("password");
const confirmPassword = document.getElementById("confirm_password");
const passwordError = document.getElementById("password-error");

function validatePasswords() {
    const mismatch =
        confirmPassword.value !== "" &&
        password.value !== confirmPassword.value;

    passwordError.classList.toggle("d-block", mismatch);
    confirmPassword.classList.toggle("is-invalid", mismatch);
    confirmPassword.setCustomValidity("");

    return !mismatch;
}

password.addEventListener("input", validatePasswords);
confirmPassword.addEventListener("input", validatePasswords);

form.addEventListener("submit", function (event) {
    if (!validatePasswords()) {
        event.preventDefault();
        confirmPassword.reportValidity();
    }
});

localStorage.setItem("lab_demo", "valoare-de-test");
document.cookie = "lab_demo=valoare-de-test; path=/";

document.getElementById("send-test-request")?.addEventListener("click", async () => {
    try {
        const response = await fetch("http://127.0.0.1:5000/api/date", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
            message: "Test din aplicația locală",
            localStorageTest: localStorage.getItem("lab_demo"),
            cookieTest: document.cookie
                .split("; ")
             .find(item => item.startsWith("lab_demo="))?.split("=")[1] ?? null
            })
        });

        console.log("Răspuns server:", await response.text());
    } catch (error) {
        console.error("Cererea a eșuat:", error);
    }
});
