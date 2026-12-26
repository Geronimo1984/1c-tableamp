// Туннель до Linux-сервера: сам восстанавливается после обрыва, ограничения времени работают и внутри SSH.
// Фрагмент TableAmp, показан для ознакомления. Полный исходный код не публикуется. Условия — в файле LICENSE.

// tunnel держит туннель открытым и поднимает его после обрыва.
func (s *session) tunnel(ctx context.Context) {
	for pause := 5 * time.Second; ; pause = min(pause*2, time.Minute) {
		started := time.Now()
		err := s.serveTunnel(ctx)
		if ctx.Err() != nil {
			return
		}
		if time.Since(started) > time.Minute {
			pause = 5 * time.Second
		}
		s.tunnelState(false, err.Error())
		select {
		case <-ctx.Done():
			return
		case <-time.After(pause):
		}
	}
}

// pipeListener: соединения внутри SSH не умеют ограничивать время ожидания, а веб-серверу это необходимо.
// Поэтому данные идут через net.Pipe, а адрес клиента остаётся настоящим.
type pipeListener struct{ net.Listener }

func (l pipeListener) Accept() (net.Conn, error) {
	outer, err := l.Listener.Accept()
	if err != nil {
		return nil, err
	}
	inner, near := net.Pipe()
	stop := func() { outer.Close(); near.Close() }
	go func() { _, _ = io.Copy(near, outer); stop() }()
	go func() { _, _ = io.Copy(outer, near); stop() }()
	return pipeConn{inner, outer.RemoteAddr()}, nil
}

type pipeConn struct {
	net.Conn
	remote net.Addr
}

func (c pipeConn) RemoteAddr() net.Addr { return c.remote }
