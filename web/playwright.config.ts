import {defineConfig} from '@playwright/test';
export default defineConfig({
 testDir:'e2e',workers:1,use:{baseURL:'http://127.0.0.1:3199'},
 webServer:[
  {command:'cd .. && .venv/bin/uvicorn backend.app:app --port 8199',port:8199,env:{MOCK_MODE:'true',MOCK_DATABASE:'e2e.sqlite'}},
  {command:'pnpm dev -H 127.0.0.1 -p 3199',port:3199,env:{API_BASE_URL:'http://127.0.0.1:8199'}}
 ]});
