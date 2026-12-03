import axios from'axios';
export const API_BASE_URL=(import.meta.env.VITE_API_BASE_URL||'http://localhost:8000/api').replace(/\/+$/,'');
export function taskWebSocketUrl(token){
  const url=new URL(API_BASE_URL);
  url.protocol=url.protocol==='https:'?'wss:':'ws:';
  url.pathname=url.pathname.replace(/\/api\/?$/,'')+'/ws/tasks';
  url.search='';
  url.searchParams.set('token',token||'');
  return url.toString();
}
const api=axios.create({baseURL:API_BASE_URL});
api.interceptors.request.use(config=>{const token=localStorage.getItem('salarite_token');if(token)config.headers.Authorization=`Bearer ${token}`;return config});
export default api;
