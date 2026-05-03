document.addEventListener('DOMContentLoaded', () => {
    // ========== 小背景随机分布初始化 ==========
    const secondaryLayers = document.querySelectorAll('.parallax-layer.layer-secondary');
    secondaryLayers.forEach((layer, index) => {
        const size = 15 + Math.random() * 10; // vw
        const left = 5 + Math.random() * (90 - size);
        const top = 5 + Math.random() * (90 - size * 0.5);
        layer.style.width = size + 'vw';
        layer.style.height = 'auto';
        layer.style.aspectRatio = '1 / 1';
        layer.style.left = left + 'vw';
        layer.style.top = top + 'vh';
        layer.style.opacity = 0.6 + Math.random() * 0.3;
        layer.classList.add('active');
    });

    // ========== 视差滚动与背景模糊 ==========
    const blurOverlay = document.querySelector('.main-bg-blur');
    let ticking = false;

    function updateParallax() {
        const scrolled = window.pageYOffset;
        const mainLayer = document.querySelector('.layer-main');

        secondaryLayers.forEach((layer, i) => {
            const speed = 0.08 + i * 0.02;
            layer.style.transform = `translateY(${scrolled * speed}px)`;
        });

        const maxBlur = 5;
        const blurFactor = Math.min(scrolled / window.innerHeight, 1);
        if (blurOverlay) {
            blurOverlay.style.backdropFilter = `blur(${blurFactor * maxBlur}px)`;
        }
        ticking = false;
    }

    window.addEventListener('scroll', () => {
        if (!ticking) {
            requestAnimationFrame(updateParallax);
            ticking = true;
        }
    });
    updateParallax();

    // ========== 日志卡片入场动画 ==========
    const logCards = document.querySelectorAll('.log-card');
    const cardObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('reveal');
                cardObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.2 });
    logCards.forEach(card => cardObserver.observe(card));

    // ========== 自定义删除确认对话框 ==========
    const modal = document.getElementById('custom-confirm-modal');
    if (modal) {
        const confirmBtn = modal.querySelector('.confirm-yes');
        const cancelBtn = modal.querySelector('.confirm-no');
        const targetForm = document.getElementById('delete-form');
        let pendingForm = null;

        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('delete-btn')) {
                e.preventDefault();
                pendingForm = e.target.closest('form');
                modal.style.display = 'flex';
            }
        });

        confirmBtn.addEventListener('click', () => {
            if (pendingForm) {
                pendingForm.submit();
            }
            modal.style.display = 'none';
            pendingForm = null;
        });

        cancelBtn.addEventListener('click', () => {
            modal.style.display = 'none';
            pendingForm = null;
        });

        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.style.display = 'none';
                pendingForm = null;
            }
        });
    }

    // ========== 樱花特效（物理模拟，温柔飘落 - 右上到左下） ==========
    if (window.EFFECTS_CONFIG.sakura !== false) {
        const sakuraContainer = document.getElementById('sakura-container');
        if (sakuraContainer) {
            const SAKURA_DENSITY = 1.5;
            const SPEED_FACTOR = 0.01;

            const BASE_PETAL_COUNT = 20;
            const gravity = 0.15 * SPEED_FACTOR;
            const airResistance = 0.999;
            const spinSpeed = 0.3 * SPEED_FACTOR;

            const MAX_PETALS = Math.round(BASE_PETAL_COUNT * SAKURA_DENSITY * 1.5);
            const petals = [];

            class SakuraPetal {
                constructor(img, x, y, vx, vy, size) {
                    this.el = img;
                    this.x = x;
                    this.y = y;
                    this.vx = vx;
                    this.vy = vy;
                    this.size = size;
                    this.rotation = Math.random() * 360;
                    this.rotationSpeed = (Math.random() - 0.5) * spinSpeed * 2;
                    this.el.style.position = 'absolute';
                    this.el.style.pointerEvents = 'none';
                    this.el.style.width = size + 'px';
                    this.el.style.opacity = 0.8 + Math.random() * 0.2;
                    this.el.style.willChange = 'transform, opacity';
                    this.updateTransform();
                }

                updateTransform() {
                    this.el.style.transform = `translate(${this.x}px, ${this.y}px) rotate(${this.rotation}deg)`;
                }

                update(deltaTime = 1) {
                    this.vy += gravity * deltaTime;
                    this.vy *= airResistance;
                    this.vx *= airResistance;
                    this.x += this.vx * deltaTime;
                    this.y += this.vy * deltaTime;
                    this.rotation += this.rotationSpeed * deltaTime;
                    this.updateTransform();

                    const w = window.innerWidth;
                    const h = window.innerHeight;
                    if (this.y > h + 50 || this.x < -100 || this.x > w + 100) return false;
                    return true;
                }
            }

            function createPetal() {
                const img = document.createElement('img');
                img.src = '/static/images/sakura_petal.png';
                const size = Math.random() * 18 + 14;
                // 起始于屏幕右侧 70%~100% 处
                const startX = window.innerWidth * (0.7 + Math.random() * 0.3);
                const startY = -size - Math.random() * 60;
                // 向左下方向飘落
                const vx = -(0.3 + Math.random() * 0.8);
                const vy = 0.7 + Math.random() * 0.8;
                const petal = new SakuraPetal(img, startX, startY, vx, vy, size);
                sakuraContainer.appendChild(img);
                petals.push(petal);
            }

            function animatePetals() {
                if (!document.hidden) {
                    const deltaTime = 1;
                    for (let i = petals.length - 1; i >= 0; i--) {
                        if (!petals[i].update(deltaTime)) {
                            petals[i].el.remove();
                            petals.splice(i, 1);
                        }
                    }
                }
                requestAnimationFrame(animatePetals);
            }

            for (let i = 0; i < Math.round(BASE_PETAL_COUNT * SAKURA_DENSITY); i++) {
                setTimeout(createPetal, i * 200);
            }

            const supplementInterval = Math.max(300, 1200 / SAKURA_DENSITY);
            setInterval(() => {
                if (document.hidden) return;
                if (petals.length < MAX_PETALS) createPetal();
            }, supplementInterval);

            requestAnimationFrame(animatePetals);
        }
    }

   // ========== 流星特效（可配置参数版） ==========
   if (window.EFFECTS_CONFIG.meteor !== false) {
        let meteorContainer = document.getElementById('meteor-container');
        if (!meteorContainer) {
            meteorContainer = document.createElement('div');
            meteorContainer.id = 'meteor-container';
            document.body.appendChild(meteorContainer);
        }

        if (!document.getElementById('meteor-styles')) {
            const style = document.createElement('style');
            style.id = 'meteor-styles';
            style.textContent = `
                #meteor-container {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    pointer-events: none;
                    z-index: 10;
                }
                .meteor {
                    position: absolute;
                    pointer-events: none;
                    will-change: transform, opacity;
                }
                .meteor-head {
                    position: absolute;
                    right: 0;
                    left: auto;
                    top: 50%;
                    transform: translateY(-50%);
                    width: var(--head-width, 16px);
                    height: var(--head-height, 8px);
                    background: #fff;
                    border-radius: 50%;
                    box-shadow: 0 0 var(--glow-spread1, 30px) var(--glow-size1, 10px) rgba(180, 210, 255, 0.9),
                                0 0 var(--glow-spread2, 60px) var(--glow-size2, 18px) rgba(140, 180, 255, 0.6);
                }
                .meteor-tail {
                    position: absolute;
                    right: var(--head-width, 16px);
                    left: auto;
                    top: 50%;
                    transform: translateY(-50%);
                    width: calc(100% - var(--head-width, 16px));
                    height: var(--tail-height, 3px);
                    background: linear-gradient(to left, rgba(255,255,255,0.95), rgba(180,200,255,0.4), transparent);
                    border-radius: 0 50% 50% 0;
                }
            `;
            document.head.appendChild(style);
        }

        const METEOR_DENSITY = 2;
        const baseInterval = 10000;
        const meteorSpeed = 4;
        const trailLength = 280;
        const headWidth = 16;
        const headHeight = 4;
        const tailHeight = 2;
        const glowSpread1 = 100;
        const glowSize1 = 10;
        const glowSpread2 = 60;
        const glowSize2 = 18;
        const angleMin = 15;
        const angleMax = 35;
        const startXMaxRatio = 0.6;
        const startYMaxRatio = 0.25;
        const distanceMinRatio = 0.5;
        const distanceMaxRatio = 0.9;
        const initBurst = 3;

        const interval = Math.max(1200, baseInterval / METEOR_DENSITY);

        function createMeteor() {
            const meteor = document.createElement('div');
            meteor.className = 'meteor';
            meteor.innerHTML = `<div class="meteor-head"></div><div class="meteor-tail"></div>`;

            meteor.style.setProperty('--head-width', headWidth + 'px');
            meteor.style.setProperty('--head-height', headHeight + 'px');
            meteor.style.setProperty('--tail-height', tailHeight + 'px');
            meteor.style.setProperty('--glow-spread1', glowSpread1 + 'px');
            meteor.style.setProperty('--glow-size1', glowSize1 + 'px');
            meteor.style.setProperty('--glow-spread2', glowSpread2 + 'px');
            meteor.style.setProperty('--glow-size2', glowSize2 + 'px');

            const startX = Math.random() * window.innerWidth * startXMaxRatio;
            const startY = Math.random() * window.innerHeight * startYMaxRatio;
            const angle = angleMin + Math.random() * (angleMax - angleMin);
            const distance = window.innerHeight * (distanceMinRatio + Math.random() * (distanceMaxRatio - distanceMinRatio));

            meteor.style.left = startX + 'px';
            meteor.style.top = startY + 'px';
            meteor.style.width = trailLength + 'px';
            meteor.style.height = '2px';
            meteor.style.transformOrigin = '100% 0';
            meteor.style.opacity = '0';

            meteorContainer.appendChild(meteor);

            const animation = meteor.animate([
                { opacity: 0, transform: `rotate(${angle}deg) translate(0, 0)`, offset: 0 },
                { opacity: 0.9, offset: 0.08 },
                { opacity: 0.7, offset: 0.4 },
                { opacity: 0, transform: `rotate(${angle}deg) translate(${distance}px, 0)`, offset: 1 }
            ], {
                duration: meteorSpeed * 1000,
                easing: 'ease-out',
                fill: 'forwards'
            });

            animation.onfinish = () => meteor.remove();
        }

        setInterval(() => {
            if (!document.hidden) createMeteor();
        }, interval);

        for (let i = 0; i < initBurst; i++) {
            setTimeout(createMeteor, i * 500);
        }
    }
});

// ========== 简洁雨雪特效（新海诚风格） ==========
(function() {
    const config = window.EFFECTS_CONFIG;
    if (!config) return;

    const rainEnabled = config.rain;
    const snowEnabled = config.snow;
    if (!rainEnabled && !snowEnabled) return;

    const probThreshold = config.weather_probability || 0.25;
    const rainLevel = config.rain_level || 'light';
    const snowLevel = config.snow_level || 'light';

    const RAIN_PRESETS = {
        light: { count: 80, minSize: 0.5, maxSize: 1.2, speed: 6, opacity: 0.35 },
        heavy: { count: 160, minSize: 0.8, maxSize: 1.8, speed: 9, opacity: 0.5 }
    };
    const SNOW_PRESETS = {
        light: { count: 60, minSize: 2.5, maxSize: 6.0, speedY: 0.4, opacity: 0.65 },
        heavy: { count: 140, minSize: 3.5, maxSize: 9.0, speedY: 0.8, opacity: 0.8 }
    };

    const canvas = document.createElement('canvas');
    canvas.id = 'weather-canvas';
    canvas.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:5;';
    document.body.appendChild(canvas);
    const ctx = canvas.getContext('2d');

    let activeWeather = null;
    let weatherEndTime = 0;
    let currentPreset = null;
    let particles = [];

    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resizeCanvas);
    resizeCanvas();

    const STORAGE_TYPE = 'weather_type';
    const STORAGE_END  = 'weather_end';

    function decideWeather() {
        const storedType = sessionStorage.getItem(STORAGE_TYPE);
        const storedEnd  = sessionStorage.getItem(STORAGE_END);
        if (storedType && storedEnd) {
            const end = parseInt(storedEnd);
            if (Date.now() < end) {
                activeWeather = storedType === 'none' ? null : storedType;
                if (activeWeather) {
                    currentPreset = activeWeather === 'rain' ? RAIN_PRESETS[rainLevel] : SNOW_PRESETS[snowLevel];
                }
                return;
            }
        }

        const rand = Math.random();
        if (rand < probThreshold) {
            const candidates = [];
            if (rainEnabled) candidates.push('rain');
            if (snowEnabled) candidates.push('snow');
            if (candidates.length > 0) {
                activeWeather = candidates[Math.floor(Math.random() * candidates.length)];
                currentPreset = activeWeather === 'rain' ? RAIN_PRESETS[rainLevel] : SNOW_PRESETS[snowLevel];
                const durationMin = 10 + Math.random() * 20;
                weatherEndTime = Date.now() + durationMin * 60 * 1000;
            } else {
                activeWeather = null;
            }
        } else {
            activeWeather = null;
        }

        sessionStorage.setItem(STORAGE_TYPE, activeWeather || 'none');
        sessionStorage.setItem(STORAGE_END, weatherEndTime ? weatherEndTime.toString() : '0');
    }

    decideWeather();

    const sakuraContainer = document.getElementById('sakura-container');
    function updateSakura() {
        if (sakuraContainer) {
            sakuraContainer.style.display = (activeWeather === 'rain' || activeWeather === 'snow') ? 'none' : '';
        }
    }
    updateSakura();

    class RainDrop {
        constructor() { this.reset(); }
        reset() {
            const p = currentPreset || RAIN_PRESETS.light;
            this.size = p.minSize + Math.random() * (p.maxSize - p.minSize);
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * -canvas.height;
            this.speed = p.speed + Math.random() * 2;
            this.len = this.size * 18;
            this.opacity = p.opacity * (0.7 + Math.random() * 0.3);
        }
        update() {
            this.y += this.speed;
            if (this.y > canvas.height + 50) {
                this.reset();
                this.y = -20;
            }
        }
        draw(ctx) {
            ctx.beginPath();
            ctx.moveTo(this.x, this.y);
            ctx.lineTo(this.x - this.speed * 0.25, this.y - this.len);
            ctx.strokeStyle = `rgba(190, 220, 255, ${this.opacity})`;
            ctx.lineWidth = this.size;
            ctx.lineCap = 'round';
            ctx.shadowColor = 'rgba(200, 230, 255, 0.6)';
            ctx.shadowBlur = this.size * 2;
            ctx.stroke();
            ctx.shadowColor = 'transparent';
            ctx.shadowBlur = 0;
        }
    }

    class SnowFlake {
        constructor() { this.reset(); }
        reset() {
            const p = currentPreset || SNOW_PRESETS.light;
            this.size = p.minSize + Math.random() * (p.maxSize - p.minSize);
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * -canvas.height;
            this.vx = (Math.random() - 0.5) * 0.5;
            this.vy = p.speedY * (0.7 + Math.random() * 0.6);
            this.opacity = p.opacity * (0.7 + Math.random() * 0.3);
            this.angle = Math.random() * Math.PI * 2;
            this.driftAmp = 0.2 + Math.random() * 0.3;
            this.driftSpeed = 0.01 + Math.random() * 0.02;
        }
        update() {
            this.y += this.vy;
            this.x += Math.sin(this.angle) * this.driftAmp;
            this.angle += this.driftSpeed;
            if (this.y > canvas.height + 30 || this.x < -50 || this.x > canvas.width + 50) {
                this.reset();
                this.y = -20;
            }
        }
        draw(ctx) {
            const gradient = ctx.createRadialGradient(this.x, this.y, 0, this.x, this.y, this.size);
            gradient.addColorStop(0, `rgba(255, 255, 255, ${this.opacity})`);
            gradient.addColorStop(0.5, `rgba(255, 255, 250, ${this.opacity * 0.6})`);
            gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
            ctx.fillStyle = gradient;
            ctx.fill();
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.size * 0.2, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255, 255, 255, ${this.opacity * 1.2})`;
            ctx.fill();
        }
    }

    function updateParticles() {
        const targetCount = currentPreset ? currentPreset.count : 0;
        while (particles.length < targetCount) {
            if (activeWeather === 'rain') particles.push(new RainDrop());
            else if (activeWeather === 'snow') particles.push(new SnowFlake());
        }
        if (particles.length > targetCount) {
            particles.length = targetCount;
        }
    }

    function animate() {
        if (activeWeather && Date.now() > weatherEndTime) {
            activeWeather = null;
            currentPreset = null;
            updateSakura();
            sessionStorage.removeItem(STORAGE_TYPE);
            sessionStorage.removeItem(STORAGE_END);
        }

        if (activeWeather) {
            updateParticles();
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            particles.forEach(p => {
                p.update();
                p.draw(ctx);
            });
        } else {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            if (particles.length > 0) particles = [];
        }
        requestAnimationFrame(animate);
    }

    requestAnimationFrame(animate);
})();