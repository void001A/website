// Native scrolling only. The bundled Lenis smooth-scroll wrapper intercepted the
// wheel and re-positioned the page every frame (and was started twice: autoRaf
// plus a manual rAF loop), which made scrolling lag and burned CPU continuously.

const mobileToggler = () =>{
	const toggler = document.querySelector('.navbar-toggler');
    const navList = document.querySelector('.navigation-list');

    if (toggler && navList) {
        toggler.addEventListener('click', () => {
            const isActive = toggler.classList.toggle('active');

            // Ensure navList also toggles properly
            if (isActive) {
                navList.classList.add('show');
            } else {
                navList.classList.remove('show');
            }
        });
    }
}

const mobileMenu = () =>{
	var dropdownNav = document.querySelectorAll('.dropdown-nav > a'); // Select all links inside .dropdown-nav
	var navBack = document.querySelectorAll('.nav-back'); // Select all nav-back buttons

	// Loop through each dropdown trigger
	dropdownNav.forEach(element => {
		element.addEventListener('click', function(event) {
			event.preventDefault();
			// Add 'open' class to the parent .dropdown-nav
			const parentDropdown = element.closest('.dropdown-nav');
			if (parentDropdown) {
				parentDropdown.classList.add('open');
			}
		});
	});

	// Loop through each nav-back button
	navBack.forEach(backButton => {
		backButton.addEventListener('click', function(event) {
			event.preventDefault();
			// Find the closest .dropdown-nav and remove the 'open' class
			const parentDropdown = backButton.closest('.dropdown-nav');
			if (parentDropdown) {
				parentDropdown.classList.remove('open');
			}
		});
	});	
}

const scriptFixedHeader = () =>{
	var header = document.querySelector('.sticky-header');
    if (!header) return;

    var scrollPosition = window.scrollY;
    // Only touch the DOM when the state actually changes.
    if (scrollPosition > 300) {
        if (!header.classList.contains('sticky-active')) header.classList.add('sticky-active');
    } else if (header.classList.contains('sticky-active')) {
        header.classList.remove('sticky-active');
    }
}

// The decorative blended cursor was removed: its fixed mix-blend-mode layer
// forced the whole page to re-composite on every scroll frame.

const textRoateElements = () => {
	var wordRoateElements = document.querySelectorAll('.word-rotate');
	if (!wordRoateElements.length) return;
	wordRoateElements.forEach((data, _) => {
		var text = $(data).text().trim();
		// Persian/Arabic letters change shape when they join, so splitting into
		// single characters renders isolated letters. Keep whole words intact.
		var isArabicScript = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/.test(text);
		var wordRoate = isArabicScript ? text.split(/\s+/).filter(Boolean) : text.split('');
		const step = 360 / wordRoate.length;
		wordRoate.forEach((el, i) => {
			$(data).closest('.word-rotate-box').append('<span class="rotate-text' + (isArabicScript ? ' rotate-word' : '') + '" style="--char-rotate :' + (i * step) + 'deg">' + el + '</span>');
		})
		$(data).remove();
	})
}

// The former "data item hover" effect created a Three.js WebGL displacement
// scene (renderer, two 2000px textures and a displacement map) for every card on
// the page, which cost tens of MB of GPU memory. The same hover feedback is
// provided by the existing CSS transitions on .featured-bx1 / .team-member.

const likeButton = () => {
	const elements = document.querySelectorAll('.btn-like');
	if (!elements.length) return;

	elements.forEach(element => {
		element.addEventListener('click', function(event) {
			event.preventDefault();
			const parentElement = this.parentElement;
			const valueElement = parentElement.querySelector(".likes");
			let userText = Number(valueElement.textContent);

			if (this.classList.contains('active')) {
				this.classList.remove('active');
				valueElement.textContent = userText - 1;
			} else {
				this.classList.add('active');
				valueElement.textContent = userText + 1;
			}
		});
	});
}

var isotopeFilters = function () {
	if (jQuery('.isotopeFilters').length > 0) {
		var $filterNav = jQuery('.nav-filters');
		var $grid = jQuery('.isotopeFilters');
		var filterValue = "";

		// Remove all and set first tab active
		$filterNav.find('li').removeClass('active');
		$filterNav.find('li:first').addClass('active');

		// Set up options
		var gutter = parseInt($grid.data('gutter') || 0, 10);
		var columnWidth = parseInt($grid.attr('data-column-width') || 0, 10);

		// Wait for images to load before initializing Isotope
		$grid.imagesLoaded(function () {
			$grid.isotope({
				itemSelector: ".action-card",
				layoutMode: 'masonry',
				masonry: {
					gutter: gutter,
					columnWidth: columnWidth || '.action-card' // fallback to element
				}
			});
		});

		// Filtering
		if ($filterNav.length) {
			$filterNav.on("click", "li", function () {
				$filterNav.find('li').removeClass('active');
				jQuery(this).addClass('active');
				filterValue = jQuery(this).attr("data-filter");

				$grid.isotope({
					filter: filterValue
				});
			});
		}
	}
};

// Call this function when page loads
document.addEventListener("DOMContentLoaded", () => {
    mobileToggler();
	mobileMenu();
	textRoateElements();
	likeButton();
	isotopeFilters();
});

window.addEventListener('scroll', () => {
	scriptFixedHeader();
}, { passive: true });


(function($) {
	'use strict';
	
	var ThemeBuilder = function(){
		
		var checkSelectorExistence = function(selectorName) {
			if(jQuery(selectorName).length > 0){return true;}else{return false;}
		};		
		
		/* Page Scroll To Top ============ */
		var pageScrollToTop = function (){
			/* page scroll top on click function */	
			jQuery("button.back-to-top").on('click',function() { 
				jQuery('html').animate({ scrollTop: 0 }, 500);
				return false;
			})

			if (jQuery("button.back-to-top").length) {
				jQuery(window).on("scroll", function() {
					var scrollWindowHeight = jQuery(window).scrollTop();
					if (scrollWindowHeight > 900) {
						jQuery("button.back-to-top").addClass('active');
					} else {
						jQuery("button.back-to-top").removeClass('active');
					}
				});
			}
			/* page scroll top on click function end*/
		}
		
		/* Set Counter Up Function */
		var setCounterUp = function(){
			if(!checkSelectorExistence('.counter')){return;}
			jQuery('.counter').counterUp({
				delay: 10,
				time: 3000
			});	
		}
		
		/* WOW ANIMATION */
		var wowAnimation = function(){
			if(!checkSelectorExistence('.wow')){return;}
			var wow = new WOW({
				boxClass:     'wow',      
				animateClass: 'animated', 
				offset:       20,          
				mobile:       false,       
				live:         false
			});
			wow.init();	
		}

		var isScrolledIntoView = function (elem){
			var $elem = $(elem);
			var $window = $(window);

			var docViewTop = $window.scrollTop();
			var docViewBottom = docViewTop + $window.height();

			var elemTop = $elem.offset().top;
			var elemBottom = elemTop + $elem.height();

			return ((elemBottom <= docViewBottom) && (elemTop >= docViewTop));
		}
		
		var splitImageAnimation = function(){
			// Never bind a per-scroll loop for elements that do not exist.
			if(!checkSelectorExistence('.split-media')){return;}
			var pending = $('.split-media');
			var reveal = function(){
				pending = pending.filter(function(){
					if(isScrolledIntoView(this)){
						$(this).addClass('split-active');
						return false;
					}
					return true;
				});
				if(!pending.length){$(window).off('scroll', reveal);}
			};
			$(window).on('scroll', reveal);
		}
		
		var initNiceSelect = function(){
			if(jQuery('.nice-select').length > 0){
				$(".nice-select").niceSelect();
			}
		}
		
		var initTooltip = function(){
			if(jQuery('[data-bs-toggle="tooltip"]').length > 0){
				$('[data-bs-toggle="tooltip"]').tooltip();
			}
		}
		
		var locationMarker = function(){
			if(jQuery('.location-marker').length > 0){
				$('.location-marker .location-pin').on('click', function () {
					const $marker = $(this).closest('.location-marker');
					const isActive = $marker.hasClass('active');

					$('.location-marker').removeClass('active');

					if (!isActive) {
						$marker.addClass('active');
					}
				});
			}
		}
		
		var magnificPopupImageView = function(){
			/* magnificPopup function */
			if(checkSelectorExistence('.magnific-image')) {
				jQuery('.magnific-image').magnificPopup({ 
					delegate: '.magnific-anchor', 
					type: 'image',
					tLoading: 'Loading image #%curr%...',
					mainClass: 'magnific-img-mobile', 
					gallery: {
						enabled: true,
						navigateByImgClick: true,
						preload: [0,1] // Will preload 0 - before current, and 1 after the current image
					},
					image: {
						tError: '<a href="%url%">The image #%curr%</a> could not be loaded.',
						titleSrc: function(item) {
							return item.el.attr('title') + '<small></small>';
						}
					}
				});
			}
			/* magnificPopup function end */
			
			/* magnificPopup for video function */
			if(checkSelectorExistence('.video')) {
				jQuery('.video').magnificPopup({ 
					type: 'iframe',
					iframe: {
						markup: '<div class="mfp-iframe-scaler">'+
								 '<div class="mfp-close"></div>'+
								 '<iframe class="mfp-iframe" frameborder="0" allowfullscreen></iframe>'+
								 '<div class="mfp-title">Some caption</div>'+
								 '</div>'
					},
					callbacks: {
						markupParse: function(template, values, item) {
							values.title = item.el.attr('title');
						}
					}
				});
			}
			
			/* magnificPopup for paly video function end*/
			if(checkSelectorExistence('.magnific-popup')) {
				$('.magnific-popup').magnificPopup({
					disableOn: 700,
					type: 'iframe',
					mainClass: 'mfp-fade',
					removalDelay: 160,
					preloader: false,
					fixedContentPos: true
				});
			}
		}
		
		var toggleTabs = function () {
			jQuery('.toggle-tab-btn .price-monthly').on('click', function () {
				jQuery('.price-monthly').addClass('active');
				jQuery('.price-yearly').removeClass('active');
			});

			jQuery('.toggle-tab-btn .price-yearly').on('click', function () {
				jQuery('.price-yearly').addClass('active');
				jQuery('.price-monthly').removeClass('active');
			});
		};


		/* Function ============ */
		return {
			initialHelper:function(){
				initNiceSelect();
				wowAnimation();
				pageScrollToTop();
				splitImageAnimation();
				initTooltip();
				locationMarker();
				magnificPopupImageView();
				toggleTabs();
			},
			
			afterLoadThePage:function(){
				setCounterUp();
			},
			
		}
		
	}(jQuery);

	/* jQuery ready  */	
	jQuery(document).ready(function() {ThemeBuilder.initialHelper();});
	
	/* jQuery Window Load */
	jQuery(window).on("load", function (e) {ThemeBuilder.afterLoadThePage();});
	
})(jQuery);