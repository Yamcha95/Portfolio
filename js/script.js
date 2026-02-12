// Attendre que le DOM soit complètement chargé
document.addEventListener("DOMContentLoaded", () => {
  // Variables
  const header = document.querySelector("header")
  const menuToggle = document.querySelector(".menu-toggle")
  const nav = document.querySelector("nav")
  const sections = document.querySelectorAll("section")
  const filterBtns = document.querySelectorAll(".filter-btn")
  const projectCards = document.querySelectorAll(".project-card")
  const contactForm = document.getElementById("contactForm")
  const formStatus = document.getElementById("formStatus")

  // Fonction pour ajouter des animations au défilement
  function addScrollAnimation() {
    sections.forEach((section) => {
      if (isElementInViewport(section) && !section.classList.contains("fadeIn")) {
        section.classList.add("fadeIn")
      }
    })
  }

  // Vérifier si un élément est visible dans la fenêtre
  function isElementInViewport(el) {
    const rect = el.getBoundingClientRect()
    return rect.top <= (window.innerHeight || document.documentElement.clientHeight) * 0.75 && rect.bottom >= 0
  }

  // Gestion du menu mobile
  if (menuToggle) {
    menuToggle.addEventListener("click", function () {
      this.classList.toggle("active")
      nav.classList.toggle("active")
    })
  }

  // Gestion du header au défilement
  window.addEventListener('scroll', () => {
    const header = document.querySelector('header');
    if (window.scrollY > 50) {
      header.style.padding = '0.5rem 0';
      header.style.background = 'rgba(0, 0, 0, 0.95)';
    } else {
      header.style.padding = '1rem 0';
      header.style.background = 'rgba(10, 10, 10, 0.85)';
    }
  });

  // Initialiser les animations au chargement
  addScrollAnimation()

  // Gestion du carrousel de compétences
  const carousel = document.querySelector(".carousel")
  const carouselItems = document.querySelectorAll(".carousel-item")
  const prevBtn = document.querySelector(".carousel-control.prev")
  const nextBtn = document.querySelector(".carousel-control.next")

  if (carousel && carouselItems.length > 0) {
    let currentIndex = 0
    const itemWidth = carouselItems[0].offsetWidth + Number.parseInt(getComputedStyle(carouselItems[0]).marginLeft) * 2
    const visibleItems = Math.floor(carousel.offsetWidth / itemWidth)
    const maxIndex = carouselItems.length - visibleItems

    // Fonction pour déplacer le carrousel
    function moveCarousel(index) {
      if (index < 0) index = 0
      if (index > maxIndex) index = maxIndex
      currentIndex = index
      carousel.style.transform = `translateX(-${currentIndex * itemWidth}px)`
    }

    // Événements des boutons de navigation
    if (prevBtn) {
      prevBtn.addEventListener("click", () => moveCarousel(currentIndex - 1))
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", () => moveCarousel(currentIndex + 1))
    }

    // Défilement automatique
    let autoScroll = setInterval(() => {
      if (currentIndex >= maxIndex) {
        moveCarousel(0)
      } else {
        moveCarousel(currentIndex + 1)
      }
    }, 3000)

    // Arrêter le défilement automatique au survol
    carousel.addEventListener("mouseenter", () => clearInterval(autoScroll))
    carousel.addEventListener("mouseleave", () => {
      autoScroll = setInterval(() => {
        if (currentIndex >= maxIndex) {
          moveCarousel(0)
        } else {
          moveCarousel(currentIndex + 1)
        }
      }, 3000)
    })

    // Gestion du tactile pour le carrousel
    let touchStartX = 0
    let touchEndX = 0

    carousel.addEventListener(
      "touchstart",
      (e) => {
        touchStartX = e.changedTouches[0].screenX
      },
      { passive: true },
    )

    carousel.addEventListener(
      "touchend",
      (e) => {
        touchEndX = e.changedTouches[0].screenX
        if (touchStartX - touchEndX > 50) {
          moveCarousel(currentIndex + 1)
        } else if (touchEndX - touchStartX > 50) {
          moveCarousel(currentIndex - 1)
        }
      },
      { passive: true },
    )
  }

  // Filtrage des projets
  if (filterBtns.length > 0 && projectCards.length > 0) {
    filterBtns.forEach((btn) => {
      btn.addEventListener("click", function () {
        // Retirer la classe active de tous les boutons
        filterBtns.forEach((btn) => btn.classList.remove("active"))
        // Ajouter la classe active au bouton cliqué
        this.classList.add("active")

        const filter = this.getAttribute("data-filter")

        projectCards.forEach((card) => {
          if (filter === "all" || card.getAttribute("data-category") === filter) {
            card.style.display = "block"
          } else {
            card.style.display = "none"
          }
        })
      })
    })
  }

  // Gestion du formulaire de contact
  if (contactForm) {
    contactForm.addEventListener("submit", function (e) {
      e.preventDefault()

      // Simuler l'envoi du formulaire
      const formData = new FormData(this)
      const name = formData.get("name")

      // Afficher un message de succès (simulation)
      formStatus.textContent = `Merci ${name} ! Votre message a été envoyé avec succès.`
      formStatus.className = "form-status success"

      // Réinitialiser le formulaire
      this.reset()

      // Masquer le message après 5 secondes
      setTimeout(() => {
        formStatus.style.display = "none"
      }, 5000)
    })
  }

  // Chargement différé des images
  const lazyImages = document.querySelectorAll('img[loading="lazy"]')
  if ("loading" in HTMLImageElement.prototype) {
    // Le navigateur prend en charge le chargement différé natif
    lazyImages.forEach((img) => {
      if (img.dataset.src) {
        img.src = img.dataset.src
      }
    })
  } else {
    // Fallback pour les navigateurs qui ne prennent pas en charge le chargement différé natif
    const lazyImageObserver = new IntersectionObserver((entries, observer) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const lazyImage = entry.target
          if (lazyImage.dataset.src) {
            lazyImage.src = lazyImage.dataset.src
          }
          lazyImage.removeAttribute("data-src")
          lazyImageObserver.unobserve(lazyImage)
        }
      })
    })

    lazyImages.forEach((lazyImage) => {
      lazyImageObserver.observe(lazyImage)
    })
  }
  async function fetchGitHubRepos() {
    const username = 'Yamcha95'; // Ton pseudo
    try {
        const response = await fetch(`https://api.github.com/users/${username}/repos?sort=updated&per_page=6`);
        const repos = await response.json();
        
        const container = document.querySelector('.github-grid');
        
        container.innerHTML = repos.map(repo => `
            <div class="github-card">
                <div class="repo-header">
                    <i class="fab fa-github"></i>
                    <span class="repo-lang">${repo.language || 'Code'}</span>
                </div>
                <h3>${repo.name}</h3>
                <p>${repo.description || 'Pas de description disponible.'}</p>
                <div class="repo-stats">
                    <span>⭐ ${repo.stargazers_count}</span>
                    <span>🍴 ${repo.forks_count}</span>
                </div>
                <a href="${repo.html_url}" target="_blank" class="repo-link">Voir le code</a>
            </div>
        `).join('');
    } catch (error) {
        console.error("Erreur lors de la récupération GitHub:", error);
    }
}

fetchGitHubRepos();
})

