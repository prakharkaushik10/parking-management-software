function toggleTheme() {
    let html = document.documentElement;
    let current = html.getAttribute("data-theme");

    if (current === "light") {
        html.setAttribute("data-theme", "dark");
        localStorage.setItem("theme", "dark");
    } else {
        html.setAttribute("data-theme", "light");
        localStorage.setItem("theme", "light");
    }
}

// Load saved theme
(function () {
    let savedTheme = localStorage.getItem("theme");
    if (savedTheme) {
        document.documentElement.setAttribute("data-theme", savedTheme);
    }
})();
