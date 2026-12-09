import uvicorn

if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8013,
                ws_ping_interval=None, ws_ping_timeout=None)
