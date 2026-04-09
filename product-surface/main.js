const revealNodes = Array.from(document.querySelectorAll("[data-reveal]"));
const routeNodes = Array.from(document.querySelectorAll("[data-route-node]"));
const stageButtons = Array.from(document.querySelectorAll("[data-stage-button]"));
const stagePanels = Array.from(document.querySelectorAll("[data-stage-panel]"));

document.body.classList.add("is-enhanced");

function revealAllRemaining() {
  revealNodes.forEach((node) => node.classList.add("is-visible"));
}

if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      }
    },
    { threshold: 0.16 }
  );

  revealNodes.forEach((node) => observer.observe(node));
} else {
  revealAllRemaining();
}

let activeRoute = 0;

function activateRoute(index) {
  routeNodes.forEach((node, nodeIndex) => {
    node.classList.toggle("is-active", nodeIndex === index);
  });
}

if (routeNodes.length > 0) {
  activateRoute(activeRoute);

  routeNodes.forEach((node, index) => {
    node.addEventListener("mouseenter", () => {
      activeRoute = index;
      activateRoute(activeRoute);
    });
  });

  window.setInterval(() => {
    activeRoute = (activeRoute + 1) % routeNodes.length;
    activateRoute(activeRoute);
  }, 2600);
}

function syncStageState(nextStage) {
  stageButtons.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.stageButton === nextStage);
  });

  stagePanels.forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.stagePanel === nextStage);
  });
}

stageButtons.forEach((button) => {
  button.addEventListener("click", () => {
    syncStageState(button.dataset.stageButton);
  });
});

window.setTimeout(revealAllRemaining, 900);
