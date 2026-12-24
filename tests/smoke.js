// Only injected into a smoke-test build. The native setter is compiled out.
(() => {
  const poll = setInterval(() => {
    const art = document.getElementById("art");
    const apply = document.getElementById("apply");
    if (
      art?.naturalWidth &&
      !apply.disabled &&
      document.querySelectorAll(".card").length >= 4
    ) {
      clearInterval(poll);
      apply.click();
    }
  }, 200);
})();
