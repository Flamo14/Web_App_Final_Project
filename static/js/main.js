/**
 * NORDIC FJORD ODYSSEY — MAIN JAVASCRIPT & JQUERY DYNAMIC EFFECTS
 * Powers:
 *  1. Smooth Page Transitions & Mobile Navigation
 *  2. Scroll-Driven Parallax, Reveal Animations & Winding Timeline Progress
 *  3. Interactive Tour Day Image Click -> jQuery .slideToggle() + Image Mask Effect
 *  4. Interactive Leaflet.js Norway 7-Stop Route Map
 *  5. Live Reservation Price & Currency Calculator (EUR / NOK / USD) via jQuery AJAX
 *  6. Interactive Star Rating Selector & Flash/Newsletter Handlers
 */

(function ($) {
  "use strict";

  $(function () {
    var prefersReducedMotion =
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* ======================================================================
       1. SMOOTH PAGE TRANSITIONS & MOBILE MENU
       ====================================================================== */
    $("body").removeClass("is-transitioning");

    $(document).on("click", "a.nav-transition-link", function (e) {
      var href = $(this).attr("href");
      if (
        prefersReducedMotion ||
        !href ||
        href.indexOf("#") === 0 ||
        e.ctrlKey ||
        e.metaKey ||
        e.shiftKey ||
        $(this).attr("target") === "_blank"
      ) {
        return;
      }
      e.preventDefault();
      $("body").addClass("is-transitioning");
      setTimeout(function () {
        window.location.href = href;
      }, 210);
    });

    $("#mobileMenuBtn").on("click", function () {
      var $nav = $("#mainNav");
      var isOpen = $nav.toggleClass("is-open").hasClass("is-open");
      $(this).attr("aria-expanded", isOpen ? "true" : "false");
    });

    // Smooth anchor scroll
    $(document).on("click", "a.smooth-scroll-link, #scrollTopBtn", function (e) {
      var targetId = $(this).attr("href");
      if (targetId && targetId.indexOf("#") === 0 && $(targetId).length) {
        e.preventDefault();
        $("html, body").animate(
          { scrollTop: $(targetId).offset().top - 78 },
          650
        );
      }
    });

    // Dismiss flash messages
    $(document).on("click", ".flash-close", function () {
      $(this).closest(".flash-message").fadeOut(280, function () {
        $(this).remove();
      });
    });

    /* ======================================================================
       2. SCROLL EFFECTS: HEADER, PARALLAX, REVEAL & TIMELINE PROGRESS
       ====================================================================== */
    var $header = $("#siteHeader");
    var $heroBg = $("#heroParallaxBg");
    var $timelineWrapper = $("#timelineWrapper");
    var $timelineFill = $("#timelineTrackFill");

    function handleScrollEffects() {
      var scrollTop = $(window).scrollTop();

      // Sticky header glassmorphism intensification
      if (scrollTop > 40) {
        $header.addClass("is-scrolled");
      } else {
        $header.removeClass("is-scrolled");
      }

      // Hero parallax effect
      if ($heroBg.length && scrollTop < 900) {
        $heroBg.css("transform", "translate3d(0, " + scrollTop * 0.24 + "px, 0)");
      }

      // Winding timeline vertical progress bar
      if ($timelineWrapper.length && $timelineFill.length) {
        var wrapTop = $timelineWrapper.offset().top;
        var wrapHeight = $timelineWrapper.outerHeight();
        var winMid = scrollTop + $(window).height() * 0.55;
        var progress = ((winMid - wrapTop) / wrapHeight) * 100;
        progress = Math.max(0, Math.min(100, progress));
        $timelineFill.css("height", progress + "%");

        // Highlight day circles as user scrolls past them
        $(".day-card").each(function () {
          var cardTop = $(this).offset().top;
          if (winMid >= cardTop + 40) {
            $(this).addClass("is-in-view");
          } else {
            $(this).removeClass("is-in-view");
          }
        });
      }
    }

    $(window).on("scroll resize", handleScrollEffects);
    handleScrollEffects();

    // IntersectionObserver for smooth reveal-on-scroll elements
    if ("IntersectionObserver" in window) {
      var revealObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              $(entry.target).addClass("is-visible");
              revealObserver.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12 }
      );

      $(".reveal-on-scroll").each(function () {
        revealObserver.observe(this);
      });
    } else {
      $(".reveal-on-scroll").addClass("is-visible");
    }

    /* ======================================================================
       3. INTERACTIVE DAY IMAGE & BUTTON CLICK -> JQUERY DYNAMIC EXPANSION
       ====================================================================== */
    function toggleDayExperience(dayNum, forceState) {
      var $card = $("#day-card-" + dayNum);
      var $panel = $("#day-details-" + dayNum);
      var $imgBox = $card.find(".day-image-interactive-box");
      var $btn = $card.find(".day-toggle-btn");
      var $promptText = $imgBox.find(".prompt-text");
      var $btnText = $btn.find(".btn-toggle-text");

      var currentlyVisible = $panel.is(":visible");
      var shouldOpen = typeof forceState === "boolean" ? forceState : !currentlyVisible;

      if (shouldOpen === currentlyVisible) {
        return;
      }

      if (shouldOpen) {
        var isSingleInteractive = typeof forceState === "undefined";
        $panel.stop(true, true).slideDown(prefersReducedMotion ? 0 : 420, function () {
          if (isSingleInteractive && $panel.is(":visible")) {
            var panelTop = $panel.offset().top;
            var viewportBottom = $(window).scrollTop() + $(window).height();
            if (panelTop + 190 > viewportBottom) {
              $("html, body").animate(
                { scrollTop: Math.max(0, panelTop - $(window).height() * 0.44) },
                prefersReducedMotion ? 0 : 460
              );
            }
          }
        });
        $imgBox.addClass("is-expanded").attr("aria-expanded", "true");
        $card.addClass("is-expanded-card");
        $btn.addClass("is-open").attr("aria-expanded", "true");
        $promptText.text("Showing Full Day " + dayNum + " Experience ✓");
        $btnText.text("Hide Day " + dayNum + " Details");
      } else {
        $panel.stop(true, true).slideUp(prefersReducedMotion ? 0 : 360);
        $imgBox.removeClass("is-expanded").attr("aria-expanded", "false");
        $card.removeClass("is-expanded-card");
        $btn.removeClass("is-open").attr("aria-expanded", "false");
        $promptText.text("Click Image to Reveal Full Day");
        $btnText.text("Explore Full Day " + dayNum + " Experience");
      }
    }

    // Click on the brush-masked day image OR the Read More button
    $(document).on("click", ".day-image-interactive-box, .day-toggle-btn", function () {
      var dayNum = $(this).data("day");
      if (dayNum) {
        toggleDayExperience(dayNum);
      }
    });

    // Keyboard accessibility (Enter or Space on the interactive image)
    $(document).on("keydown", ".day-image-interactive-box", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        var dayNum = $(this).data("day");
        if (dayNum) {
          toggleDayExperience(dayNum);
        }
      }
    });

    // Expand All / Collapse All buttons
    $("#expandAllDaysBtn").on("click", function () {
      $(".day-card").each(function () {
        toggleDayExperience($(this).data("day"), true);
      });
    });

    $("#collapseAllDaysBtn").on("click", function () {
      $(".day-card").each(function () {
        toggleDayExperience($(this).data("day"), false);
      });
    });

    /* ======================================================================
       4. INTERACTIVE LEAFLET.JS NORWAY 7-STOP EXPEDITION MAP
       ====================================================================== */
    if ($("#norwayLeafletMap").length && typeof L !== "undefined") {
      var map = L.map("norwayLeafletMap", {
        scrollWheelZoom: false,
      }).setView([63.4, 9.5], 5);

      // Local Django OSM Tile Proxy (Sends compliant User-Agent & caches tiles, preventing 403/API key errors)
      L.tileLayer("/api/map-tile/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 18,
      }).addTo(map);

      var routeCoordinates = [];
      var markersByDay = {};

      $("#mapStopsList .map-stop-btn").each(function () {
        var dayNum = $(this).data("day");
        var lat = parseFloat($(this).data("lat"));
        var lng = parseFloat($(this).data("lng"));
        var title = $(this).data("title");
        var location = $(this).data("location");

        if (!isNaN(lat) && !isNaN(lng)) {
          routeCoordinates.push([lat, lng]);

          var nordicPinIcon = L.divIcon({
            className: "nordic-map-pin-wrapper",
            html:
              '<div style="width:30px;height:30px;border-radius:50%;background:linear-gradient(135deg,#0284c7,#0b1e33);' +
              'color:#fff;font-weight:700;font-size:13px;display:flex;align-items:center;justify-content:center;' +
              'border:2.5px solid #e0f2fe;box-shadow:0 4px 12px rgba(11,30,51,0.45);">' +
              dayNum +
              "</div>",
            iconSize: [30, 30],
            iconAnchor: [15, 15],
            popupAnchor: [0, -14],
          });

          var marker = L.marker([lat, lng], { icon: nordicPinIcon }).addTo(map);
          marker.bindPopup(
            '<div style="font-family:sans-serif;padding:2px 4px;">' +
            '<strong style="color:#0b1e33;">' + title + "</strong><br>" +
            '<span style="color:#0369a1;font-size:12px;">📍 ' + location + "</span><br>" +
            '<a href="#day-card-' + dayNum + '" class="smooth-scroll-link" style="color:#0284c7;font-weight:600;font-size:12px;">Jump to Day ' + dayNum + " ↑</a>" +
            "</div>"
          );
          markersByDay[dayNum] = marker;
        }
      });

      if (routeCoordinates.length > 1) {
        var polyline = L.polyline(routeCoordinates, {
          color: "#0284c7",
          weight: 3.5,
          dashArray: "8, 8",
          opacity: 0.92,
        }).addTo(map);
        map.fitBounds(polyline.getBounds(), { padding: [38, 38] });
      }

      $(document).on("click", ".map-stop-btn", function () {
        $(".map-stop-btn").removeClass("active");
        $(this).addClass("active");
        var dayNum = $(this).data("day");
        var lat = parseFloat($(this).data("lat"));
        var lng = parseFloat($(this).data("lng"));
        if (!isNaN(lat) && !isNaN(lng)) {
          map.flyTo([lat, lng], 8, { duration: 1.1 });
          if (markersByDay[dayNum]) {
            markersByDay[dayNum].openPopup();
          }
        }
      });
    }

    /* ======================================================================
       5. RESERVATION PAGE LIVE PRICE & CURRENCY CALCULATOR (JQUERY AJAX)
       ====================================================================== */
    var $reservationForm = $("#reservationBookingForm");
    if ($reservationForm.length) {
      var $slotSelect = $("#id_date_slot");
      var $guestsInput = $("#id_guests_count");
      var $currencyInput = $("#id_currency");

      function getMaxAllowedGuests() {
        var $opt = $slotSelect.find("option:selected");
        var avail = parseInt($opt.data("available-seats"), 10);
        if (isNaN(avail) || avail < 1) {
          avail = 12;
        }
        return Math.min(12, avail);
      }

      function refreshLivePrice() {
        var slotId = $slotSelect.val();
        var $selectedOpt = $slotSelect.find("option:selected");
        var maxAllowed = getMaxAllowedGuests();
        var availSeats = parseInt($selectedOpt.data("available-seats"), 10) || maxAllowed;

        $guestsInput.attr("max", maxAllowed);
        var guests = parseInt($guestsInput.val(), 10) || 1;
        guests = Math.max(1, Math.min(maxAllowed, guests));
        $guestsInput.val(guests);

        $("#guestMinusBtn").prop("disabled", guests <= 1);
        $("#guestPlusBtn").prop("disabled", guests >= maxAllowed);
        if (guests >= maxAllowed) {
          $("#guestLimitHint").text("Max " + maxAllowed + " seat(s) available for this date");
        } else {
          $("#guestLimitHint").text("Up to " + maxAllowed + " seats available");
        }

        var currency = $currencyInput.val() || "EUR";

        // Update active currency pill button
        $(".currency-pill-btn").removeClass("active");
        $('.currency-pill-btn[data-currency="' + currency + '"]').addClass("active");

        // Update clean date & season/seat availability labels in calculator card
        var cleanDateRange = $selectedOpt.data("date-range") || $selectedOpt.text();
        var seasonName = $selectedOpt.data("season") || "";
        $("#calcSelectedDates").text(cleanDateRange);
        $("#calcSelectedAvailability").text(
          (seasonName ? seasonName + " • " : "") + availSeats + " seats left"
        );
        $("#calcSelectedGuests").text(guests + (guests === 1 ? " Traveler" : " Travelers"));

        $.ajax({
          url: "/api/exchange-rates/",
          method: "GET",
          data: {
            slot_id: slotId,
            guests: guests,
            currency: currency,
          },
          success: function (data) {
            var sym = data.symbol;
            var totalFormatted = parseFloat(data.total_converted).toLocaleString("en-US", {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            });
            var perGuestFormatted = parseFloat(data.per_guest_converted).toLocaleString("en-US", {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            });

            var $totalEl = $("#calcTotalPrice");
            if (data.currency === "NOK") {
              $totalEl.text(totalFormatted + " kr (NOK)");
              $("#calcPerGuestPrice").text(perGuestFormatted + " kr / guest");
            } else {
              $totalEl.text(sym + totalFormatted + " " + data.currency);
              $("#calcPerGuestPrice").text(sym + perGuestFormatted + " / guest");
            }

            $("#calcBaseEurNote").text(
              "Base EUR total: €" +
                parseFloat(data.total_eur).toLocaleString("en-US", { minimumFractionDigits: 2 })
            );

            if (data.currency === "EUR") {
              $("#calcExchangeRateNote").text("Direct EUR pricing • Official rate");
            } else if (data.rates && data.rates[data.currency]) {
              $("#calcExchangeRateNote").text(
                "Live ECB Rate: 1 EUR = " +
                  parseFloat(data.rates[data.currency]).toFixed(2) +
                  " " +
                  data.currency
              );
            }

            if (!prefersReducedMotion && $totalEl.length) {
              $totalEl.removeClass("is-price-updated");
              void $totalEl[0].offsetWidth;
              $totalEl.addClass("is-price-updated");
            }
          },
        });
      }

      $slotSelect.on("change", refreshLivePrice);
      $guestsInput.on("input change", refreshLivePrice);
      $currencyInput.on("change", refreshLivePrice);

      $(document).on("click", ".currency-pill-btn", function () {
        var chosenCurr = $(this).data("currency");
        $currencyInput.val(chosenCurr).trigger("change");
      });

      $(document).on("click", ".guest-step-btn", function () {
        var step = parseInt($(this).data("step"), 10) || 0;
        var current = parseInt($guestsInput.val(), 10) || 1;
        var maxAllowed = getMaxAllowedGuests();
        var nextVal = Math.max(1, Math.min(maxAllowed, current + step));
        $guestsInput.val(nextVal).trigger("change");
      });

      refreshLivePrice();
    }

    /* ======================================================================
       6. REVIEWS STAR RATING SELECTOR (HOVER PREVIEW + CLICK) & NEWSLETTER
       ====================================================================== */
    var starDescriptions = {
      5: "5 / 5 — Exceptional Odyssey!",
      4: "4 / 5 — Memorable Journey",
      3: "3 / 5 — Good Experience",
      2: "2 / 5 — Fair Experience",
      1: "1 / 5 — Needs Improvement",
    };

    function renderStarRatingState(targetVal, isHoverPreview) {
      var val = Math.max(1, Math.min(5, parseInt(targetVal, 10) || 5));
      $(".star-picker-btn").each(function () {
        var starVal = parseInt($(this).data("value"), 10);
        $(this).toggleClass("is-filled", starVal <= val);
        $(this).toggleClass("is-hover-preview", Boolean(isHoverPreview && starVal <= val));
      });
      $("#starRatingLabel").text(starDescriptions[val] || starDescriptions[5]);
    }

    if ($("#starPickerRow").length) {
      renderStarRatingState($("#id_rating").val() || 5, false);
    }

    $(document).on("mouseenter", ".star-picker-btn", function () {
      var hoverVal = parseInt($(this).data("value"), 10) || 5;
      renderStarRatingState(hoverVal, true);
    });

    $(document).on("mouseleave", "#starPickerRow", function () {
      var committedVal = parseInt($("#id_rating").val(), 10) || 5;
      renderStarRatingState(committedVal, false);
    });

    $(document).on("click", ".star-picker-btn", function () {
      var val = parseInt($(this).data("value"), 10) || 5;
      $("#id_rating").val(val);
      renderStarRatingState(val, false);
    });

    $("#newsletterForm").on("submit", function (e) {
      e.preventDefault();
      var email = $("#newsletterEmail").val().trim();
      if (email && email.indexOf("@") > 0) {
        $("#newsletterFeedback").text("✦ Thank you! You are subscribed to our Nordic Midnight Sun dispatch.");
        $("#newsletterEmail").val("");
      } else {
        $("#newsletterFeedback").text("Please enter a valid email address.");
      }
    });
  });
})(jQuery);
