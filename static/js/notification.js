notification();
setInterval(notification, 30000);

async function notification() {
    const response = await fetch('/notification');
    const data = await response.json();
    const notiAmount = document.querySelector('.noti');
    notiAmount.dataset.notification = data.length;
    notiAmount.setAttribute('aria-label', `Friend requests (${data.length})`);
    const ui = document.querySelector('.friend-requests');
    ui.innerHTML = '';
    if (data.length === 0) {
        const emptyMessage = document.createElement('p');
        emptyMessage.classList.add('empty-notifications');
        emptyMessage.textContent = 'No new friend requests.';
        ui.appendChild(emptyMessage);
    }
    for (const row of data) {
        const notiContainer = document.querySelector(
            '.sub-container.friend-requests',
        );
        const img = document.createElement('img');
        const div = document.createElement('div');
        const p = document.createElement('p');
        const a = document.createElement('a');
        img.src = `../static/users-profile-images/${row.profile_picture}`;
        img.alt = 'Profile of a user';
        a.href = `/profile/${row.sender_id}`;
        img.classList.add('profile-picture');
        div.classList.add('sub-container');
        p.textContent = 'has sent you a friend request!';
        notiContainer.appendChild(div);
        div.appendChild(a);
        a.appendChild(img);
        div.appendChild(p);
    }
}

const notiButton = document.querySelector('.noti');
notiButton.addEventListener('click', () => {
    const ui = document.querySelector('.notification-popup');

    const isOpen = ui.classList.toggle('show');
    notiButton.setAttribute('aria-expanded', String(isOpen));
});
