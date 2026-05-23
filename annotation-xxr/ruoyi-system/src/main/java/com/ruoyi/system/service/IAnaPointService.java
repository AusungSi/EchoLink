package com.ruoyi.system.service;

import java.util.List;
import com.ruoyi.system.domain.AnaPoint;

/**
 * 点Service接口
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
public interface IAnaPointService 
{
    /**
     * 查询点
     * 
     * @param id 点主键
     * @return 点
     */
    public AnaPoint selectAnaPointById(Long id);

    /**
     * 查询点列表
     * 
     * @param anaPoint 点
     * @return 点集合
     */
    public List<AnaPoint> selectAnaPointList(AnaPoint anaPoint);

    /**
     * 新增点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    public int insertAnaPoint(AnaPoint anaPoint);

    /**
     * 修改点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    public int updateAnaPoint(AnaPoint anaPoint);

    /**
     * 批量删除点
     * 
     * @param ids 需要删除的点主键集合
     * @return 结果
     */
    public int deleteAnaPointByIds(Long[] ids);

    /**
     * 删除点信息
     * 
     * @param id 点主键
     * @return 结果
     */
    public int deleteAnaPointById(Long id);
}
