document.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const info = await formSubmit(form);
    console.log(info);
    if (info['status'] === 'failed') {
        errorOutput(info);
    }
    if (info['status'] === 'success') {
        window.location.href = '/';
    }
});

function errorOutput(info) {
    // Remove exisitng errors elements first
    removeErrorsP();

    for (const [field, error] of Object.entries(info)) {

        if (field === "status") {
            continue;
        }
        const p = document.createElement('p');
        p.textContent = error;
        p.classList.add('error-input');
        const input = document.querySelector(`[name="${field}"]`);
        const div = input.parentElement;
        console.log(input);
        div.appendChild(p);
        if (field === 'password') {
            input.value = '';
        }
        input.style.borderColor = 'red';
    }
    setTimeout(removeErrorsP, 2000);
}

function removeErrorsP() {
    const divs = document.querySelectorAll('.input-container');
    divs.forEach((div) => {
        const ps = div.querySelectorAll('p');
        ps.forEach((p) => {
            p.remove();
        });
    });
    const inputs = document.querySelectorAll('.input-container input');
    inputs.forEach((input) => {
        input.style.borderColor = '#252525';
    });
}

async function formSubmit(form) {
    let response;
    console.log(form.action);
    if (form.action.includes('/register')) {
        response = await fetch('/register', {
            method: 'POST',
            body: new FormData(form),
        });
    } else {
        response = await fetch('/login', {
            method: 'POST',
            body: new FormData(form),
        });
    }
    const data = await response.json();

    if (!data) {
        form.reset();
    }
    return data;
}
