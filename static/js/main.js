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

    // ========== 樱花特效（全屏飘落 + 完全参数化） ==========
    if (window.EFFECTS_CONFIG.sakura !== false) {
        const sakuraContainer = document.getElementById('sakura-container');
        if (!sakuraContainer) return;

        /* ==========================================
           🌸 可调参数 – 修改下面的数字即可改变特效
           ========================================== */
        const CONFIG = {
            // —— 花瓣尺寸 ——
            petalMinSize: 8,          // 最小花瓣宽度 (px)
            petalMaxSize: 25,         // 最大花瓣宽度 (px)

            // —— 透明度 ——
            petalMinOpacity: 0.6,     // 最小透明度
            petalMaxOpacity: 0.95,    // 最大透明度

            // —— 飘落速度 ——
            minVx: -1.2,              // 水平向左最小速度 (px/帧)
            maxVx: -0.3,              // 水平向左最大速度 (越接近0越慢)
            minVy: 0.6,               // 垂直下落最小速度
            maxVy: 1.6,               // 垂直下落最大速度

            // —— 重力与空气阻力 ——
            gravity: 0.0012,          // 重力加速度（增大则下落越来越快）
            airResistance: 0.999,     // 空气阻力（1 为无阻力，越小减速越快）

            // —— 水平摆动（摇曳感）——
            swingAmpMin: 0.2,         // 最小摆动幅度 (px)
            swingAmpMax: 1.0,         // 最大摆动幅度
            swingFreqMin: 0.008,      // 最小摆动频率
            swingFreqMax: 0.028,      // 最大摆动频率

            // —— 旋转 ——
            rotationSpeed: 1,       // 基准旋转速度 (度/帧)，建议 0.5~3.0
            rotationRandomMin: 0.6,   // 随机旋转速度下限倍率 (每个花瓣实际速度 = rotationSpeed * 随机系数)
            rotationRandomMax: 1.4,   // 随机旋转速度上限倍率
            randomDirection: true,    // 是否随机顺/逆时针（true 更自然）

            // —— 密度与数量 ——
            baseCountFactor: 20,      // 屏幕宽度 / 此值 = 基础花瓣数
            density: 1.6,             // 密度系数（影响最大花瓣数和补充间隔）
            maxPetalsMultiplier: 1.8, // 最大花瓣数 = 基础花瓣数 * density * 此值

            // —— 时间控制 ——
            initialDelayBetween: 180, // 初始花瓣之间的延时 (ms)
            supplementIntervalBase: 1000, // 补充间隔基准 (ms)，实际间隔 = base / density
            minSupplementInterval: 250   // 最小补充间隔 (ms)
        };
        /* ========================================== */

        const w = window.innerWidth;
        const baseCount = Math.round(w / CONFIG.baseCountFactor);
        const maxPetals = Math.round(baseCount * CONFIG.density * CONFIG.maxPetalsMultiplier);
        const supplementInterval = Math.max(
            CONFIG.minSupplementInterval,
            CONFIG.supplementIntervalBase / CONFIG.density
        );

        const petals = [];

        class SakuraPetal {
            constructor(img) {
                this.el = img;
                this.reset();
            }

            reset() {
                const cfg = CONFIG;
                // 随机尺寸
                this.size = cfg.petalMinSize + Math.random() * (cfg.petalMaxSize - cfg.petalMinSize);
                // 起始位置：全屏顶部随机
                this.x = Math.random() * window.innerWidth;
                this.y = -this.size - Math.random() * 120;
                // 速度
                this.vx = cfg.minVx + Math.random() * (cfg.maxVx - cfg.minVx);
                this.vy = cfg.minVy + Math.random() * (cfg.maxVy - cfg.minVy);
                // 旋转
                this.rotation = Math.random() * 360;
                const speedBase = cfg.rotationSpeed;
                const randomFactor = cfg.rotationRandomMin + Math.random() * (cfg.rotationRandomMax - cfg.rotationRandomMin);
                this.rotationSpeed = speedBase * randomFactor;
                if (cfg.randomDirection && Math.random() < 0.5) {
                    this.rotationSpeed *= -1;
                }
                // 摆动
                this.swingAmp = cfg.swingAmpMin + Math.random() * (cfg.swingAmpMax - cfg.swingAmpMin);
                this.swingFreq = cfg.swingFreqMin + Math.random() * (cfg.swingFreqMax - cfg.swingFreqMin);
                this.swingPhase = Math.random() * Math.PI * 2;
                this.time = 0;

                // 样式
                this.el.style.position = 'absolute';
                this.el.style.pointerEvents = 'none';
                this.el.style.width = this.size + 'px';
                this.el.style.opacity = cfg.petalMinOpacity + Math.random() * (cfg.petalMaxOpacity - cfg.petalMinOpacity);
                this.el.style.willChange = 'transform, opacity';
                this.updateTransform();
            }

            updateTransform() {
                this.el.style.transform = `translate(${this.x}px, ${this.y}px) rotate(${this.rotation}deg)`;
            }

            update(deltaTime = 1) {
                const cfg = CONFIG;
                this.vy += cfg.gravity * deltaTime;
                this.vy *= cfg.airResistance;
                this.vx *= cfg.airResistance;

                this.time += deltaTime;
                const swingOffset = Math.sin(this.time * this.swingFreq + this.swingPhase) * this.swingAmp;

                this.x += (this.vx + swingOffset) * deltaTime;
                this.y += this.vy * deltaTime;
                this.rotation += this.rotationSpeed * deltaTime;
                this.updateTransform();

                // 离开屏幕判定
                const ww = window.innerWidth;
                const wh = window.innerHeight;
                if (this.y > wh + 80 || this.x < -120 || this.x > ww + 120) {
                    return false;
                }
                return true;
            }
        }

        // 创建花瓣并加入容器
        function createPetal() {
            const img = document.createElement('img');
            img.src = '/static/images/sakura_petal.png';
            const petal = new SakuraPetal(img);
            sakuraContainer.appendChild(img);
            petals.push(petal);
            return petal;
        }

        // 动画循环
        function animatePetals() {
            if (!document.hidden) {
                for (let i = petals.length - 1; i >= 0; i--) {
                    if (!petals[i].update(1)) {
                        petals[i].el.remove();
                        petals.splice(i, 1);
                    }
                }
            }
            requestAnimationFrame(animatePetals);
        }

        // 初始生成
        for (let i = 0; i < baseCount; i++) {
            setTimeout(createPetal, i * CONFIG.initialDelayBetween);
        }

        // 持续补充
        setInterval(() => {
            if (document.hidden) return;
            if (petals.length < maxPetals) createPetal();
        }, supplementInterval);

        requestAnimationFrame(animatePetals);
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