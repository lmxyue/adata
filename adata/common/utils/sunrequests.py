# -*- coding: utf-8 -*-
"""
代理:https://jahttp.zhimaruanjian.com/getapi/

@desc: adata 请求工具类
@author: 1nchaos
@time:2023/3/30
@log: 封装请求次数
"""

import threading
import time
from urllib.parse import urlparse

import requests


class SunProxy(object):
    _data = {}
    _instance_lock = threading.Lock()

    def __init__(self):
        pass

    def __new__(cls, *args, **kwargs):
        if not hasattr(SunProxy, "_instance"):
            with SunProxy._instance_lock:
                if not hasattr(SunProxy, "_instance"):
                    SunProxy._instance = object.__new__(cls)

    @classmethod
    def set(cls, key, value):
        cls._data[key] = value

    @classmethod
    def get(cls, key):
        return cls._data.get(key)

    @classmethod
    def delete(cls, key):
        if key in cls._data:
            del cls._data[key]


class RateLimiter(object):
    """
    频率限制器，按域名每分钟限制请求次数
    """
    _instance_lock = threading.Lock()
    _domain_requests = {}
    _default_limit = 30  # 默认每分钟30次请求

    def __new__(cls, *args, **kwargs):
        if not hasattr(RateLimiter, "_instance"):
            with RateLimiter._instance_lock:
                if not hasattr(RateLimiter, "_instance"):
                    RateLimiter._instance = object.__new__(cls)
        return RateLimiter._instance

    @classmethod
    def get_domain(cls, url):
        """
        从URL中提取域名
        """
        parsed_url = urlparse(url)
        return parsed_url.netloc

    @classmethod
    def check_rate_limit(cls, url, limit=None):
        """
        检查并限制请求频率
        :param url: 请求URL
        :param limit: 自定义限制次数，默认30次/分钟
        """
        domain = cls.get_domain(url)
        current_time = time.time()
        limit = limit or cls._default_limit

        # 初始化域名的请求记录
        if domain not in cls._domain_requests:
            cls._domain_requests[domain] = []

        # 清理一分钟前的请求记录
        cls._domain_requests[domain] = [t for t in cls._domain_requests[domain] if current_time - t < 60]

        # 检查是否超过限制
        if len(cls._domain_requests[domain]) >= limit:
            # 计算需要等待的时间
            oldest_time = cls._domain_requests[domain][0]
            wait_time = 60 - (current_time - oldest_time)
            if wait_time > 0:
                time.sleep(wait_time)
            # 清理过期记录并重新检查
            cls._domain_requests[domain] = [t for t in cls._domain_requests[domain] if current_time - t < 60]

        # 记录本次请求时间
        cls._domain_requests[domain].append(time.time())


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self.rate_limiter = RateLimiter()

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, rate_limit=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param rate_limit: 频率限制，每分钟请求次数，默认30次
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 1. 频率限制检查
        self.rate_limiter.check_rate_limit(url, rate_limit)
        # 2. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 3. 请求数据结果
        res = None
        for i in range(times):
            if wait_time:
                time.sleep(wait_time / 1000)
            res = requests.request(method=method, url=url, proxies=proxies, **kwargs)
            if res.status_code in (200, 404):
                return res
            time.sleep(retry_wait_time / 1000)
            if i == times - 1:
                return res
        return res

    def __get_proxies(self, proxies):
        """
        获取代理配置
        """
        if proxies is None:
            proxies = {}
        is_proxy = SunProxy.get('is_proxy')
        ip = SunProxy.get('ip')
        proxy_url = SunProxy.get('proxy_url')
        if not ip and is_proxy and proxy_url:
            ip = requests.get(url=proxy_url).text.replace('\r\n', '') \
                .replace('\r', '').replace('\n', '').replace('\t', '')
        if is_proxy and ip:
            proxies = {'https': f"http://{ip}", 'http': f"http://{ip}"}
        return proxies


sun_requests = SunRequests()
