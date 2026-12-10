export function today() {
  return new Date().toLocaleDateString("en-CA"); // "YYYY-MM-DD" in local time
}

export function currentMonth() {
  return today().slice(0, 7); // "YYYY-MM"
}

export function money(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}