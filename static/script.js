let serversData = null;
        let currentTheme = localStorage.getItem('theme') || 'light';
        let isCompact = localStorage.getItem('compact') === 'true';

        // Инициализация темы
        function initTheme() {
            if (currentTheme === 'dark') {
                document.body.classList.add('dark-theme');
                document.querySelector('.theme-toggle i').className = 'fas fa-sun';
            }
            if (isCompact) {
                document.body.classList.add('compact');
            }
        }

        // Переключение темы
        function toggleTheme() {
            const icon = document.querySelector('.theme-toggle i');
            if (currentTheme === 'light') {
                document.body.classList.add('dark-theme');
                currentTheme = 'dark';
                icon.className = 'fas fa-sun';
            } else {
                document.body.classList.remove('dark-theme');
                currentTheme = 'light';
                icon.className = 'fas fa-moon';
            }
            localStorage.setItem('theme', currentTheme);
        }

        // Переключение компактного режима
        function toggleCompact() {
            isCompact = !isCompact;
            document.body.classList.toggle('compact', isCompact);
            localStorage.setItem('compact', isCompact);
        }

        // Загрузка данных
        async function loadData() {
            try {
                showLoading(true);
                const response = await fetch('/api/servers');
                if (!response.ok) throw new Error(`HTTP ${response.status}`);

                serversData = await response.json();
                renderAll();
            } catch (error) {
                console.error('Ошибка загрузки:', error);
                showError('Ошибка соединения с сервером');
            } finally {
                showLoading(false);
            }
        }

        // Отображение статистики
        function renderStats() {
            if (!serversData?.summary) return;

            const s = serversData.summary;
            const statsBar = document.getElementById('statsBar');

            statsBar.innerHTML = `
                <div class="stat-item">
                    <div class="stat-value">${s.total_servers}</div>
                    <span>Серверы</span>
                </div>
                <div class="stat-item">
                    <div class="stat-value success">${s.ok_servers}</div>
                    <span>OK</span>
                </div>
                <div class="stat-item">
                    <div class="stat-value error">${s.error_servers}</div>
                    <span>Ошибки</span>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${s.total_cameras}</div>
                    <span>Камеры</span>
                </div>
                <div class="stat-item">
                    <div class="stat-value success">${s.active_cameras}</div>
                    <span>Активные</span>
                </div>
                <div class="stat-item">
                    <div class="stat-value ${getHealthColor(s.overall_health)}">
                        ${s.overall_health}%
                    </div>
                    <span>Здоровье</span>
                </div>
            `;
        }

        // Отображение серверов
        function renderServers() {
            if (!serversData?.servers) return;

            const grid = document.getElementById('serversGrid');
            grid.innerHTML = '';

            serversData.servers.forEach(server => {
                const serverEl = createServerElement(server);
                grid.appendChild(serverEl);
            });
        }

        // Создание элемента сервера
        function createServerElement(server) {
            const div = document.createElement('div');
            div.className = 'server-card';

            const healthClass = getHealthClass(server.health_percentage);
            const hasCameras = server.cameras?.length > 0;

            div.innerHTML = `
                <div class="server-header">
                    <div class="server-info">
                        <div class="server-name">${server.name}</div>
                        <div class="server-host">${server.host}</div>
                    </div>
                    <div class="server-status ${server.status === 'ok' ? 'status-ok' : 'status-error'}">
                        ${server.status === 'ok' ? '✓ OK' : '✗ ERROR'}
                    </div>
                </div>
                
                <div class="server-metrics">
                    <div class="metric">
                        <div class="metric-value">${server.cameras_count}</div>
                        <div class="metric-label">Всего</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value success">${server.cameras_active}</div>
                        <div class="metric-label">Активны</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value ${server.cameras_errors > 0 ? 'error' : ''}">
                            ${server.cameras_errors}
                        </div>
                        <div class="metric-label">Ошибки</div>
                    </div>
                </div>
                
                <div class="health-bar">
                    <div class="health-fill ${healthClass}" 
                         style="width: ${Math.min(server.health_percentage, 100)}%"></div>
                </div>
                
                ${hasCameras ? `
                    <button class="cameras-toggle" onclick="toggleCameras(this)">
                        <span>Камеры (${server.cameras.length})</span>
                        <i class="fas fa-chevron-down"></i>
                    </button>
                    <div class="cameras-container">
                        ${server.cameras.map(cam => `
                            <div class="camera-item">
                                <div class="camera-name">
                                    <span class="camera-status">
                                        <span class="status-dot ${cam.status === 'Ok' ? 'ok' : 'error'}"></span>
                                        ${cam.camera_name || 'Без имени'}
                                    </span>
                                </div>
                                <div class="camera-id" title="${cam.camera_id || ''}">
                                    ${(cam.camera_id || '').substring(0, 8)}...
                                </div>
                                ${cam.WriteVideoMbps !== undefined ? `
                                    <div class="camera-metric">
                                        ${cam.WriteVideoMbps.toFixed(1)} Мб/с
                                    </div>
                                ` : '<div class="camera-metric">—</div>'}
                            </div>
                        `).join('')}
                    </div>
                ` : ''}
                
                ${server.error ? `
                    <div class="error-msg" style="margin-top: 8px;">
                        <i class="fas fa-exclamation-circle"></i> ${server.error}
                    </div>
                ` : ''}
            `;

            return div;
        }

        // Переключение списка камер
        function toggleCameras(button) {
            const container = button.nextElementSibling;
            const icon = button.querySelector('i');

            container.classList.toggle('expanded');
            icon.classList.toggle('fa-chevron-down');
            icon.classList.toggle('fa-chevron-up');
        }

        // Обновление времени
        function updateTimestamp() {
            const el = document.getElementById('timestamp');
            const now = new Date();
            el.textContent = `Последнее обновление: ${now.toLocaleTimeString('ru-RU')}`;
        }

        // Вспомогательные функции
        function getHealthClass(percentage) {
            if (percentage >= 70) return 'health-high';
            if (percentage >= 30) return 'health-medium';
            return 'health-low';
        }

        function getHealthColor(percentage) {
            if (percentage >= 70) return 'success';
            if (percentage >= 30) return 'warning';
            return 'error';
        }

        function showLoading(show) {
            const grid = document.getElementById('serversGrid');
            if (show) {
                grid.innerHTML = `
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>Загрузка данных...</p>
                    </div>
                `;
            }
        }

        function showError(message) {
            const grid = document.getElementById('serversGrid');
            grid.innerHTML = `
                <div class="error-msg">
                    <i class="fas fa-exclamation-triangle"></i>
                    <strong>Ошибка:</strong> ${message}
                </div>
            `;
        }

        function renderAll() {
            renderStats();
            renderServers();
            updateTimestamp();
        }

        // Автообновление
        function startAutoRefresh(interval = 3600000) {
            setInterval(loadData, interval);
        }

        // Инициализация
        document.addEventListener('DOMContentLoaded', () => {
            initTheme();
            loadData();
            startAutoRefresh();
        });