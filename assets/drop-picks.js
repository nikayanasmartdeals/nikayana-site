// Shows live deals from the latest Daily Deal Drop inside a guide.
// <div id="picks" data-max="25" data-words="coffee|mug"></div>: optional top price and words to look for first.
(function () {
  var box = document.getElementById('picks');
  if (!box || !window.fetch) return;
  var max = parseFloat(box.getAttribute('data-max')) || Infinity;
  var words = box.getAttribute('data-words') ? new RegExp(box.getAttribute('data-words'), 'i') : null;
  fetch('drop.html').then(function (r) { return r.ok ? r.text() : ''; }).then(function (html) {
    var page = new DOMParser().parseFromString(html, 'text/html');
    var deals = Array.prototype.map.call(page.querySelectorAll('#drop .ddrop'), function (el) {
      var num = function (q) { var n = el.querySelector(q); return n ? parseFloat(n.textContent.replace(/[^0-9.]/g, '')) || 0 : 0; };
      var name = el.querySelector('.dt b');
      return { el: el, price: num('.dp'), off: num('.dpct'), match: words && name && words.test(name.textContent) ? 1 : 0 };
    }).filter(function (d) { return d.price > 0 && d.price <= max; });
    deals.sort(function (a, b) { return b.match - a.match || b.off - a.off; });
    if (!deals.length) return;
    var date = (page.querySelector('.lead') || document.createElement('p')).textContent.match(/[A-Z][a-z]{2} \d{1,2}/);
    var h = document.createElement('h2');
    h.textContent = 'US deals from Nika\'s Daily Deal Drop' + (date ? ' (' + date[0] + ')' : '');
    box.appendChild(h);
    deals.slice(0, 4).forEach(function (d) {
      var n = d.el.querySelector('.dn');
      if (n) n.remove();
      box.appendChild(document.importNode(d.el, true));
    });
    var p = document.createElement('p'), a = document.createElement('a');
    a.href = 'drop.html'; a.className = 'btn'; a.textContent = 'See every Drop deal';
    p.appendChild(a); box.appendChild(p);
  }).catch(function () {});
})();
