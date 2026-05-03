document.addEventListener('DOMContentLoaded', () => {
    const grid = document.getElementById('anime-grid');
    const spinner = document.getElementById('loading-spinner');
    if (!grid) return;

    let page = 1;
    let loading = false;
    let hasNext = true;
    let observerActive = true;

    function loadAnimes() {
        if (loading || !hasNext) return;
        loading = true;
        spinner.style.display = 'block';
        fetch(`/anime/api/list?page=${page}`)
            .then(res => res.json())
            .then(data => {
                if (data.animes && data.animes.length > 0) {
                    data.animes.forEach(anime => {
                        const card = createCard(anime);
                        grid.appendChild(card);
                        // 触发入场动画
                        requestAnimationFrame(() => {
                            card.classList.add('reveal');
                        });
                    });
                    page++;
                    hasNext = data.has_next;
                } else if (page === 1) {
                    grid.innerHTML = '<div class="empty-notice" style="grid-column:1/-1; text-align:center; padding:40px; color:#c71585;">暂无动画数据</div>';
                }
                loading = false;
                spinner.style.display = 'none';
            })
            .catch(() => {
                if (page === 1) grid.innerHTML = '<div class="empty-notice" style="grid-column:1/-1; text-align:center; padding:40px; color:#c71585;">加载失败</div>';
                loading = false;
                spinner.style.display = 'none';
            });
    }

    function createCard(anime) {
        const card = document.createElement('div');
        card.className = 'anime-card';
        card.innerHTML = `
            <div class="card-inner">
                <img src="${anime.cover_url}" alt="${anime.name}" class="cover-img" loading="lazy">
                <div class="card-overlay">
                    <h3>${anime.name}</h3>
                    <p><strong>话数：</strong>${anime.num || '未知'}</p>
                    <p><strong>放送：</strong>${anime.time || '未公开'}</p>
                    <p class="desc">${(anime.description || '').replace(/\n/g, '<br>')}</p>
                </div>
            </div>
        `;
        return card;
    }

    // 将哨兵放在网格外部（父容器底部），避免破坏 grid 布局
    const wrapper = document.querySelector('.anime-page-wrapper');
    const sentinel = document.createElement('div');
    sentinel.style.height = '1px';
    sentinel.style.width = '100%';
    wrapper.appendChild(sentinel);

    const observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && hasNext && !loading) {
            loadAnimes();
        }
    });
    observer.observe(sentinel);

    // 首屏加载
    loadAnimes();
});

