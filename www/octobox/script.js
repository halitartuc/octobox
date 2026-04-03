// Octobox Interactive Scripts

document.addEventListener('DOMContentLoaded', () => {
    // Scroll Animation Observer
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const revealOnScroll = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('reveal');
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    const animateElements = document.querySelectorAll('.animate-in');
    animateElements.forEach(el => revealOnScroll.observe(el));

    // Smooth Scroll for Navigation
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Logo Hover Effect
    const logo = document.querySelector('.logo');
    logo.addEventListener('mouseover', () => {
        logo.style.transform = 'scale(1.05)';
    });
    logo.addEventListener('mouseleave', () => {
        logo.style.transform = 'scale(1)';
    });

    // Mockup Card Interactions
    const cards = document.querySelectorAll('.mock-card');
    cards.forEach(card => {
        card.addEventListener('mouseover', () => {
            card.style.borderColor = 'var(--primary)';
            card.style.background = 'rgba(254, 69, 0, 0.05)';
        });
        card.addEventListener('mouseleave', () => {
            card.style.borderColor = 'var(--border)';
            card.style.background = 'rgba(255, 255, 255, 0.03)';
        });
    });
});
